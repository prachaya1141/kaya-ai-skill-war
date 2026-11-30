"""AI pipeline ตอนแจ้งรับ: classify (vision) → retrieve (ฐานข้อมูล + ความรู้) → generate (คำแนะนำไทย)
ตัวเลขทั้งหมดคำนวณด้วยโค้ด LLM เขียนได้แต่ข้อความ และถูกตรวจซ้ำว่าไม่มีตัวเลขนอกที่ส่งให้"""
import json
import re
import time
import uuid

from pydantic import BaseModel

from app.ai import jobs, provider, settings, training, vision
from app.core import clock, db


class AdviceItem(BaseModel):
    material: str
    advice: str


class Guidance(BaseModel):
    text: str
    items: list[AdviceItem]


SYSTEM = (
    "คุณเป็นผู้ช่วยแนะนำการแยกขยะรีไซเคิลให้ครัวเรือนในกรุงเทพฯ ตอบเป็น JSON ตาม schema เท่านั้น เป็นภาษาไทยสั้น ๆ สุภาพ\n"
    "ต่อวัสดุ 1 ข้อ: advice 1–2 ประโยค บอกวิธีเตรียม (ล้าง ทำให้แห้ง แกะฝา ฯลฯ) ถ้าไม่รับให้บอกเหตุผล และบอกว่าไปโรงงาน/ร้านไหน\n"
    "ห้ามสร้างตัวเลขใหม่ ห้ามคำนวณ ถ้าจะพูดถึงจำนวนหรือเงิน ให้ใช้เฉพาะตัวเลขที่ให้ไว้ในข้อมูลเท่านั้น\n"
    "text: สรุปรวมไม่เกิน 2 ประโยค ใช้ข้อมูลอ้างอิงที่ให้มาเท่านั้น ห้ามแต่งข้อเท็จจริงเพิ่ม"
)


def _round2(x: float) -> float:
    import math
    return math.floor(x * 100 + 0.5) / 100


def _log(provider_name, model, task, ms, ok, error, user_id, trace_id, step, summary):
    provider._log(provider_name, model, task, ms, 0, None, None, ok, error, user_id, trace_id, step, summary)


def _has_row(trace_id, step) -> bool:
    return bool(db.one("SELECT 1 AS x FROM ai_calls WHERE trace_id=? AND step=?", (trace_id, step)))


def _template(m: dict, count: int, est_kg: float, est_value: float) -> str:
    name = m["name_th"]
    if not m.get("accepted", True):
        return f"{name}: ระบบไม่รับรีไซเคิล แยกออกจากถุงแล้วทิ้งเป็นขยะทั่วไป"
    dest = f" ส่งต่อที่ {m['partner']}" if m.get("partner") else ""
    rule = (" " + m["rule"]) if m.get("rule") else ""
    return f"{name}: ล้างให้สะอาดและทำให้แห้งก่อนใส่ถุง{rule}{dest}"


_NUM = re.compile(r"\d+(?:[.,]\d+)?")


def _numbers_ok(texts: list[str], allowed: set[str]) -> bool:
    for t in texts:
        for n in _NUM.findall(t):
            n = n.replace(",", "")
            if n not in allowed:
                try:
                    if f"{float(n):g}" in allowed:
                        continue
                except ValueError:
                    pass
                return False
    return True


def _fmt(x) -> list[str]:
    try:
        f = float(x)
    except (TypeError, ValueError):
        return []
    return [f"{f:g}", f"{f:.2f}", f"{f:.1f}", str(int(f)) if f == int(f) else f"{f:g}"]


def run_intake(photo_id, user_id) -> dict:
    trace_id = uuid.uuid4().hex[:12]
    steps = []

    # ---------- classify ----------
    jobs.progress("classify", 0.2)
    st = settings.get()
    t0 = time.time()
    examples, hints, terr = [], [], ""
    try:  # ตัวอย่างที่คนยืนยัน + คำใบ้ ล้มต้องไม่ทำให้ pipeline ล้ม
        examples = training.examples_for((), st["fewshot"]) if st["fewshot"] else []
        hints = training.hint_lines() if st["hints"] else []
    except Exception as e:
        terr = f"{type(e).__name__}: {str(e)[:100]}"
    rag_ms = int((time.time() - t0) * 1000)
    t0 = time.time()
    vis = vision.analyze_photo(photo_id, user_id, trace_id=trace_id, examples=examples, hints=hints)
    ms = int((time.time() - t0) * 1000)
    if vis["mode"] != "manual" and examples:
        try:
            training.mark_used([e["id"] for e in examples])
        except Exception:
            pass
    try:  # เก็บผลจริงของ AI ไว้กับรูป (ใช้ตอนเก็บตัวอย่างสอน)
        db.run("UPDATE photos SET ai_json=?, ai_mode=?, ai_error=? WHERE id=?",
               (json.dumps({"model": vis.get("model", ""), "bags": [{"items": b["items"]} for b in vis["bags"]]}, ensure_ascii=False),
                vis["mode"], "; ".join(vis.get("notes", []))[:300], photo_id))
    except Exception:
        pass
    mode = vis["mode"]
    bags = vis["bags"]
    n_items = sum(i["count"] for b in bags for i in b["items"])
    if mode == "manual":
        csum = "AI ใช้ไม่ได้ จึงให้กรอกจำนวนเอง" + (": " + vis["notes"][0] if vis["notes"] else "")
    else:
        csum = f"พบ {len(bags)} ภาชนะ นับได้ {n_items} ชิ้น"
        if examples or hints:
            csum += f" · ใช้ตัวอย่างที่คนยืนยัน {len(examples)} รูป คำใบ้ {len(hints)} ข้อ"
    if not _has_row(trace_id, "classify"):
        _log("none", "", "vision", ms, True, csum, user_id, trace_id, "classify", csum)
    steps.append({"step": "classify", "model": vis.get("model", ""), "ms": ms, "summary": csum, "mode": mode})

    # ---------- retrieve ----------
    jobs.progress("retrieve", 0.55)
    t0 = time.time()
    counts: dict[str, int] = {}
    kgs: dict[str, float] = {}
    kg_map = vision._kg_map()
    for b in bags:
        for it in b["items"]:
            counts[it["material"]] = counts.get(it["material"], 0) + it["count"]
            kgs[it["material"]] = kgs.get(it["material"], 0.0) + it["count"] * kg_map.get(it["material"], 0)
    mats = list(counts)
    ctx, refs, rerr = {}, [], ""
    try:
        from app.services import knowledge
        ctx = knowledge.material_context(mats) if mats else {}
        names = " ".join(ctx.get(m, {}).get("name_th", m) for m in mats)
        refs = knowledge.search(names + " " + " ".join(b["label"] for b in bags), mats, 4) if mats else []
    except Exception as e:  # ความรู้ล้มต้องไม่ทำให้ pipeline ล้ม
        rerr = f"{type(e).__name__}: {str(e)[:120]}"
    ms = int((time.time() - t0) * 1000)
    rsum = (f"ดึงราคา/โรงงาน {len(ctx)} วัสดุ ข้อมูลอ้างอิง {len(refs)} รายการ "
            f"ตัวอย่างที่คนยืนยัน {len(examples)} รูป คำใบ้ {len(hints)} ข้อ") + (" (ดึงความรู้ไม่สำเร็จ)" if rerr or terr else "")
    if hints:
        rsum += " · คำใบ้: " + " | ".join(h[:60] for h in hints[:2])
    ms += rag_ms
    _log("db", "", "retrieve", ms, not rerr, rerr, user_id, trace_id, "retrieve", rsum)
    steps.append({"step": "retrieve", "model": "", "ms": ms, "summary": rsum, "mode": "db"})

    # ---------- generate ----------
    jobs.progress("generate", 0.75)
    facts, allowed = [], set()
    for m in mats:
        c = ctx.get(m, {"name_th": m, "price_per_kg": 0, "accepted": True, "factory": None, "partner": None, "rule": ""})
        est_kg = round(kgs[m], 2)
        value = _round2(kgs[m] * (c.get("price_per_kg") or 0)) if c.get("accepted", True) else 0.0
        facts.append({"material": m, "name_th": c["name_th"], "count": counts[m], "est_kg": est_kg, "est_value": value,
                      "accepted": c.get("accepted", True), "factory": c.get("factory"), "partner": c.get("partner"),
                      "rule": c.get("rule", "")})
        for v in (counts[m], est_kg, value, c.get("price_per_kg") or 0):
            allowed.update(_fmt(v))
    lines = [f"- {f['material']} ({f['name_th']}): {f['count']} ชิ้น, ประมาณ {f['est_kg']} กก., มูลค่าประมาณ {f['est_value']} บาท, "
             f"{'รับ' if f['accepted'] else 'ไม่รับ'}, ปลายทาง: {f['partner'] or 'ยังไม่ระบุ'}, ข้อกำหนด: {f['rule'] or '-'}"
             for f in facts]
    ref_lines = [f"- {r.get('title', '')}: {r.get('text', '')}" for r in refs]
    for r in refs:
        for n in _NUM.findall(f"{r.get('title', '')} {r.get('text', '')}"):
            allowed.add(n)
    user_text = "วัสดุที่พบ (ตัวเลขคำนวณโดยระบบแล้ว):\n" + "\n".join(lines) + \
        ("\n\nข้อมูลอ้างอิง:\n" + "\n".join(ref_lines) if ref_lines else "")
    t0 = time.time()
    source, gmodel, note, advice, text = "rules", "", "", {}, ""
    if facts:
        res = provider.call("generate", Guidance, SYSTEM, user_text, user_id=user_id, trace_id=trace_id,
                            step="generate", summary="เขียนคำแนะนำภาษาไทยต่อวัสดุ")
        if res["ok"]:
            g = res["parsed"]
            texts = [g.text] + [i.advice for i in g.items]
            if _numbers_ok(texts, allowed):
                advice = {i.material: i.advice for i in g.items}
                text = g.text
                source = {"ollama": "ai_local", "claude": "ai", "mock": "mock"}[res["provider"]]
                gmodel = res["model"]
            else:
                note = "AI ใส่ตัวเลขที่ระบบไม่ได้ส่งให้ จึงใช้ข้อความแม่แบบแทน"
        else:
            note = ("AI เขียนคำแนะนำไม่สำเร็จ: " + res["error"]) if res["error"] else "ไม่มี AI ที่ใช้ได้ จึงใช้ข้อความแม่แบบ"
    items = []
    for f in facts:
        a = advice.get(f["material"]) or _template(f, f["count"], f["est_kg"], f["est_value"])
        items.append({"material": f["material"], "name_th": f["name_th"], "advice": a, "accepted": f["accepted"],
                      "factory": f["factory"], "partner": f["partner"], "count": f["count"],
                      "est_kg": f["est_kg"], "est_value": f["est_value"]})
    if not text:
        text = "ไม่พบวัสดุในรูป กรอกจำนวนเองได้" if not facts else "คำแนะนำจากข้อความแม่แบบของระบบ (ไม่ใช่ผลจาก AI)"
    ms = int((time.time() - t0) * 1000)
    gsum = (f"เขียนคำแนะนำ {len(items)} วัสดุ" if source != "rules" else f"ใช้ข้อความแม่แบบ {len(items)} วัสดุ") + (f" · {note}" if note else "")
    if not _has_row(trace_id, "generate"):
        _log("rules", "", "generate", ms, True, note, user_id, trace_id, "generate", gsum)
    steps.append({"step": "generate", "model": gmodel, "ms": ms, "summary": gsum, "mode": source})
    jobs.progress("generate", 0.95)

    return {"trace_id": trace_id, "photo_id": photo_id, "mode": mode, "model": vis.get("model", ""), "bags": bags,
            "notes": vis.get("notes", []),
            "examples_used": len(examples), "hints_used": len(hints), "hints": hints,
            "guidance": {"text": text, "items": items, "source": source, "note": note},
            "steps": steps, "created_at": clock.now().isoformat(timespec="seconds")}
