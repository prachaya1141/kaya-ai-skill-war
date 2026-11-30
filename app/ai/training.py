"""สอน AI ด้วยตัวอย่างที่คนยืนยัน (few-shot ตอน classify) · ไม่มีการฝึกโมเดล
ลำดับ: สมาชิกอนุญาต → เก็บรูป+จำนวนที่ยืนยัน (collect_from_request) → คนขับตรวจตรงทุกถุง = ยืนยัน (mark_verified)
→ อนุมัติอัตโนมัติถ้าเปิด หรือผู้ดูแลกดใช้เอง → examples_for ส่งเป็น few-shot ให้รูปถัดไป"""
import json

from app.ai import settings
from app.core import clock, db

_DEFAULT_BOX = {"x": 0.05, "y": 0.05, "w": 0.9, "h": 0.9}


def _loads(v, default):
    try:
        return json.loads(v) if v else default
    except (TypeError, ValueError):
        return default


def _answer(bags: list[dict]) -> dict:
    """รูปแบบเดียวกับ vision.Analysis เพื่อใช้เป็นคำตอบตัวอย่างได้ตรง ๆ"""
    cs = []
    for b in bags:
        items = [{"material": i["material"], "count": int(i["count"])} for i in (b.get("items") or []) if int(i.get("count") or 0) > 0]
        cs.append({"name": b.get("name") or b.get("label") or "ถุง", "box": b.get("box") or _DEFAULT_BOX,
                   "container_type": b.get("container_type") or "bag", "size": b.get("size") or "M",
                   "count_mode": b.get("count_mode") or "exact", "visibility": b.get("visibility") or "full",
                   "mixed": bool(b.get("mixed")) or len(items) > 1, "items": items, "prep_advice": ""})
    n = sum(i["count"] for c in cs for i in c["items"])
    return {"observation": "confirmed by member", "summary": f"พบ {len(cs)} ภาชนะ นับได้ {n} ชิ้น",
            "confidence": 1.0, "retake_advice": "", "containers": cs}


def _counts(bags) -> dict:
    out: dict[str, int] = {}
    for b in bags:
        for i in b.get("items") or []:
            out[i["material"]] = out.get(i["material"], 0) + int(i.get("count") or 0)
    return {k: v for k, v in out.items() if v > 0}


def collect_from_request(request_id):
    """เรียกหลังสร้างคำขอที่สมาชิกอนุญาตใช้รูป · 1 ตัวอย่างต่อรูป · เรียกซ้ำได้"""
    st = settings.get()
    req = db.one("SELECT id, user_id, allow_training FROM requests WHERE id=?", (request_id,))
    if not req or not req["allow_training"] or not st["collect"]:
        return None
    bags = db.q("SELECT name, label, photo_id, box, container_type, size, mixed, count_mode, visibility, ai_items, items "
                "FROM bags WHERE request_id=? AND photo_id IS NOT NULL ORDER BY id", (request_id,))
    by_photo: dict[int, list] = {}
    for b in bags:
        b["box"], b["items"], b["ai_items"] = _loads(b["box"], None), _loads(b["items"], []), _loads(b["ai_items"], None)
        by_photo.setdefault(b["photo_id"], []).append(b)
    made = 0
    for pid, bs in by_photo.items():
        if db.one("SELECT 1 AS x FROM training_samples WHERE photo_id=? AND request_id=?", (pid, request_id)):
            continue
        ph = db.one("SELECT ai_mode, ai_json FROM photos WHERE id=? AND user_id=?", (pid, req["user_id"]))
        if not ph:
            continue
        saved = _loads(ph["ai_json"], {}) or {}
        has_ai = any(b["ai_items"] is not None for b in bs)
        label = _counts(bs)
        if not label:
            continue  # ไม่มีจำนวนที่ยืนยัน ใช้เป็นตัวอย่างไม่ได้
        ai_side = [{**b, "items": b["ai_items"] or []} for b in bs]
        ai_counts = _counts(ai_side) if has_ai else {}
        edited = (not has_ai) or ai_counts != label
        db.run("INSERT INTO training_samples(photo_id,request_id,user_id,created_at,ai_mode,ai_model,ai_json,label_json,edited,"
               "verified,approved,used_count) VALUES(?,?,?,?,?,?,?,?,?,0,0,0)",
               (pid, request_id, req["user_id"], clock.now().isoformat(timespec="seconds"), ph["ai_mode"] or "manual",
                saved.get("model", ""), json.dumps({"counts": ai_counts} if has_ai else {"counts": {}}, ensure_ascii=False),
                json.dumps({"counts": label, "answer": _answer(bs)}, ensure_ascii=False), 1 if edited else 0))
        made += 1
    return made


def mark_verified(request_id):
    """คนขับตรวจรับแล้ว: พบทุกถุงและไม่มีถุงที่ไม่ตรง = ยืนยัน (+ อนุมัติอัตโนมัติถ้าเปิด)"""
    try:
        bags = db.q("SELECT found, mismatch FROM bags WHERE request_id=?", (request_id,))
        if not bags or not all(b["found"] and not b["mismatch"] for b in bags):
            return 0
        auto = 1 if settings.get()["auto_approve"] else 0
        with db.LOCK:
            db.run("UPDATE training_samples SET verified=1, approved=CASE WHEN ?=1 THEN 1 ELSE approved END WHERE request_id=?",
                   (auto, request_id))
        return 1
    except Exception:
        return None  # ต้องไม่ทำให้การตรวจรับของคนขับล้ม


def examples_for(materials=(), n=2) -> list[dict]:
    """ตัวอย่างที่อนุมัติแล้ว: วัสดุซ้อนกับ materials มากสุดก่อน (ไม่ระบุ = ล่าสุดก่อน) คืน [{id, photo_id, image, answer, materials}]"""
    if n <= 0:
        return []
    want = set(materials or [])
    rows = db.q("SELECT t.id, t.photo_id, t.label_json, p.image, p.thumb FROM training_samples t JOIN photos p ON p.id=t.photo_id "
                "WHERE t.approved=1 AND t.verified=1 ORDER BY t.id DESC LIMIT 200")
    scored = []
    for r in rows:
        lab = _loads(r["label_json"], {})
        mats = set((lab.get("counts") or {}).keys())
        if not lab.get("answer") or not (r["image"] or r["thumb"]):
            continue
        scored.append((len(mats & want) if want else 0, r["id"], r, mats, lab))
    scored.sort(key=lambda s: (-s[0], -s[1]))
    out, seen = [], set()
    for _, _, r, mats, lab in scored:
        key = frozenset(mats)
        if key in seen and len(scored) > n:  # เลี่ยงตัวอย่างวัสดุชุดเดียวกันซ้ำ ถ้ามีให้เลือกพอ
            continue
        seen.add(key)
        out.append({"id": r["id"], "photo_id": r["photo_id"], "image": r["image"] or r["thumb"],
                    "answer": json.dumps(lab["answer"], ensure_ascii=False), "materials": sorted(mats)})
        if len(out) >= n:
            break
    if len(out) < n:  # เติมจากที่ข้ามไป
        have = {o["id"] for o in out}
        for _, _, r, mats, lab in scored:
            if r["id"] not in have and len(out) < n:
                out.append({"id": r["id"], "photo_id": r["photo_id"], "image": r["image"] or r["thumb"],
                            "answer": json.dumps(lab["answer"], ensure_ascii=False), "materials": sorted(mats)})
    return out


def mark_used(ids):
    for i in ids:
        db.run("UPDATE training_samples SET used_count=used_count+1 WHERE id=?", (i,))


def hint_lines(limit=3) -> list[str]:
    """คำใบ้สั้น ๆ: (1) ที่ AI เคยนับผิดจากตัวอย่างที่อนุมัติ (2) ความรู้เรื่องนับถุงจาก app/knowledge"""
    lines = []
    rows = db.q("SELECT ai_json, label_json FROM training_samples WHERE approved=1 AND verified=1 AND edited=1 "
                "ORDER BY id DESC LIMIT 20")
    for r in rows:
        a = (_loads(r["ai_json"], {}) or {}).get("counts") or {}
        b = (_loads(r["label_json"], {}) or {}).get("counts") or {}
        if not a:
            continue  # AI ไม่ได้ตอบ (กรอกเอง) ไม่ใช่ความผิดพลาดที่เรียนรู้ได้
        for m in sorted(set(a) | set(b)):
            if a.get(m, 0) != b.get(m, 0):
                lines.append(f"เคยนับ {m} เป็น {a.get(m, 0)} ชิ้น แต่ที่ถูกคือ {b.get(m, 0)} ชิ้น")
                break
        if len(lines) >= limit:
            break
    try:
        from app.services import knowledge
        for h in knowledge.search("นับชิ้น ขนาดถุง ภาชนะ ถุงรวม", (), 2):
            if h.get("id") in ("mixed-bag", "bag-size"):
                lines.append(f"{h['title']}: {h['text'][:160]}")
    except Exception:
        pass
    return lines[:limit + 2]


def summary() -> dict:
    r = db.one("SELECT COUNT(*) AS total, COALESCE(SUM(verified),0) AS verified, COALESCE(SUM(approved),0) AS approved, "
               "COALESCE(SUM(edited),0) AS edited, COALESCE(SUM(used_count),0) AS used FROM training_samples")
    return {k: int(r[k]) for k in ("total", "verified", "approved", "edited", "used")}


def list_samples(limit=100) -> list[dict]:
    rows = db.q("SELECT t.id, t.photo_id, t.request_id, t.user_id, t.created_at, t.ai_mode, t.ai_model, t.ai_json, t.label_json, "
                "t.edited, t.verified, t.approved, t.used_count, u.display_name FROM training_samples t "
                "LEFT JOIN users u ON u.id=t.user_id ORDER BY t.id DESC LIMIT ?", (limit,))
    out = []
    for r in rows:
        out.append({"id": r["id"], "photo_id": r["photo_id"], "request_id": r["request_id"], "user_id": r["user_id"],
                    "member": r["display_name"], "created_at": r["created_at"], "ai_mode": r["ai_mode"], "ai_model": r["ai_model"],
                    "ai_counts": (_loads(r["ai_json"], {}) or {}).get("counts", {}),
                    "label_counts": (_loads(r["label_json"], {}) or {}).get("counts", {}),
                    "edited": bool(r["edited"]), "verified": bool(r["verified"]), "approved": bool(r["approved"]),
                    "used_count": r["used_count"], "thumb": f"/api/photos/{r['photo_id']}.jpg?thumb=1"})
    return out
