"""แจ้งรับแทน: เจ้าหน้าที่พิมพ์สิ่งที่สมาชิกพูดทางโทรศัพท์ → AI 3 ขั้น (classify → retrieve → generate) เสนอคำขอ
propose ไม่สร้างอะไรในฐานข้อมูลนอกจากบันทึก ai_calls · confirm สร้างคำขอแทนสมาชิกหลังเจ้าหน้าที่กดยืนยัน
ตัวเลข (หน่วย กก. มูลค่า) คำนวณด้วยโค้ดเท่านั้น · AI ใช้ไม่ได้ = โหมดกรอกเอง (ไม่ใช้ผลจำลองเป็นทางสำรอง)"""
import re
import time
import uuid

from pydantic import BaseModel

from app.ai import provider
from app.core import clock, db
from app.core.errors import AppError
from app.domain import constants as C
from app.services import catalog, pickup_request as pr


class BagOut(BaseModel):
    size: str  # S | M | L
    items: list["ItemOut"]


class ItemOut(BaseModel):
    material: str
    count: int


BagOut.model_rebuild()


class Classified(BaseModel):
    bags: list[BagOut]
    window_id: int  # 1-4 ตามที่พูด · 0 = ไม่ได้พูดถึง
    day_offset: int  # 0 วันนี้ 1 พรุ่งนี้ ... · -1 = ไม่ได้พูดถึง
    address_hint: str


class AdviceItem(BaseModel):
    material: str
    advice: str


class Guidance(BaseModel):
    summary: str
    items: list[AdviceItem]


_NUM = re.compile(r"\d+(?:[.,]\d+)?")


def _log(prov, model, task, ms, ok, error, user_id, trace_id, step, summary):
    provider._log(prov, model, task, ms, 0, None, None, ok, error, user_id, trace_id, step, summary)


def _src(res) -> str:
    return {"ollama": "ai_local", "claude": "ai", "mock": "mock"}.get(res["provider"], "manual")


def _no_ai_msg(res) -> str:
    return res.get("error") or "ไม่มี AI ที่ใช้ได้ในตอนนี้ — เปิดหน้า “ตั้งค่า AI” หรือกรอกคำขอเองด้านล่าง"


def _fmt(x) -> list[str]:
    try:
        f = float(x)
    except (TypeError, ValueError):
        return []
    return [f"{f:g}", f"{f:.2f}", f"{f:.1f}", str(int(f))]


def _clean_bags(raw, mats: dict) -> list[dict]:
    out = []
    for b in raw or []:
        merged: dict[str, int] = {}
        for it in b.get("items") or []:
            m, n = it.get("material"), int(it.get("count") or 0)
            if m in mats and 0 < n <= 1000:
                merged[m] = merged.get(m, 0) + n
        if merged:
            size = b.get("size") if b.get("size") in C.BAG_UNITS else "M"
            out.append({"size": size, "items": [{"material": k, "count": v} for k, v in merged.items()]})
    return out[:26]


def totals(bags: list[dict]) -> dict:
    mats = {m["code"]: m for m in catalog.materials()}
    return pr.request_totals(bags, mats, C.BAG_UNITS)


def members() -> list[dict]:
    rows = db.q("SELECT id, display_name, phone, address, lat, lng, member_type FROM users WHERE role='member' ORDER BY id")
    for r in rows:
        r["has_location"] = r["lat"] is not None and r["lng"] is not None
    return rows


def propose(text: str, member_id: int | None, staff: dict) -> dict:
    text = (text or "").strip()
    if len(text) < 3:
        raise AppError(400, "พิมพ์หรือวางสิ่งที่สมาชิกบอกทางโทรศัพท์ก่อน อย่างน้อยหนึ่งประโยค")
    if len(text) > 2000:
        raise AppError(400, "ข้อความยาวเกินไป ตัดให้เหลือไม่เกิน 2000 ตัวอักษร")
    mats = {m["code"]: m for m in catalog.materials()}
    trace_id = uuid.uuid4().hex[:12]
    uid = staff["id"]
    steps = []

    # ---------- classify ----------
    t0 = time.time()
    codes = ", ".join(f"{c}={m['name_th']}" for c, m in mats.items())
    system = (
        "คุณช่วยเจ้าหน้าที่จดคำขอรับของรีไซเคิลจากคำพูดของสมาชิกทางโทรศัพท์ ตอบเป็น JSON ตาม schema เท่านั้น\n"
        f"material ต้องเป็นรหัสหนึ่งใน: {codes}\n"
        "bags: ถุงละหนึ่งรายการ size เป็น S, M หรือ L (ไม่ระบุให้ใช้ M) items คือวัสดุและจำนวนชิ้นที่พูดถึง "
        "ถ้าพูดว่า 'สองถุง' ให้แยกเป็น 2 ถุง ถ้าไม่บอกจำนวนชิ้นให้ใส่ count เป็น 0\n"
        "window_id: 1=09–11, 2=11–13, 3=13–15, 4=15–17 ถ้าไม่ได้พูดถึงใส่ 0 · day_offset: 0 วันนี้ 1 พรุ่งนี้ ไม่ได้พูดถึงใส่ -1\n"
        "address_hint: ที่อยู่ที่พูด ถ้าไม่มีใส่ข้อความว่าง ห้ามแต่งข้อมูลที่ไม่ได้ถูกพูดถึง")
    res = provider.call("classify", Classified, system, text, user_id=uid, trace_id=trace_id,
                        step="classify", summary="แยกวัสดุ จำนวนถุง ช่วงเวลา จากคำพูด")
    ms = int((time.time() - t0) * 1000)
    bags: list[dict] = []
    window_id = None
    pickup_date = None
    address_hint = ""
    mode, model, error = "manual", "", ""
    if res["ok"]:
        c = res["parsed"]
        bags = _clean_bags([b.model_dump() for b in c.bags], mats)
        window_id = c.window_id if c.window_id in {w["id"] for w in C.WINDOWS} else None
        if 0 <= c.day_offset <= C.PICKUP_DAYS_AHEAD:
            pickup_date = (clock.today().fromordinal(clock.today().toordinal() + c.day_offset)).isoformat()
        address_hint = (c.address_hint or "")[:200]
        mode, model = _src(res), res["model"]
        csum = f"พบ {len(bags)} ถุง" + (f" นัด{clock.date_label(clock.today().fromordinal(clock.today().toordinal() + c.day_offset))}" if pickup_date else "")
    else:
        error = _no_ai_msg(res)
        csum = "AI ใช้ไม่ได้ จึงให้เจ้าหน้าที่กรอกเอง: " + error
        _log("none", "", "classify", ms, True, error, uid, trace_id, "classify", csum)
    steps.append({"step": "classify", "model": model, "ms": ms, "summary": csum, "mode": mode})

    # ---------- retrieve ----------
    t0 = time.time()
    used = sorted({i["material"] for b in bags for i in b["items"]})
    ctx, refs, rerr = {}, [], ""
    try:
        from app.services import knowledge
        ctx = knowledge.material_context(used) if used else {}
        refs = knowledge.search(text, used, 4) if (used or text) else []
    except Exception as e:
        rerr = f"{type(e).__name__}: {str(e)[:120]}"
    ms = int((time.time() - t0) * 1000)
    rsum = f"ดึงราคา/โรงงาน {len(ctx)} วัสดุ และข้อมูลอ้างอิง {len(refs)} รายการ" + (" (ดึงความรู้ไม่สำเร็จ)" if rerr else "")
    _log("db", "", "retrieve", ms, not rerr, rerr, uid, trace_id, "retrieve", rsum)
    steps.append({"step": "retrieve", "model": "", "ms": ms, "summary": rsum, "mode": "db"})

    # ---------- generate (เฉพาะเมื่อ classify ใช้ AI ได้และพบวัสดุ) ----------
    t0 = time.time()
    tot = totals(bags) if bags else {"units": 0, "est_kg": 0, "est_value": 0}
    advice_src, advice_text, advice_items, note = "manual", "", [], ""
    if bags:
        facts, allowed = [], set()
        counts: dict[str, int] = {}
        for b in bags:
            for i in b["items"]:
                counts[i["material"]] = counts.get(i["material"], 0) + i["count"]
        for m in used:
            c = ctx.get(m, {})
            facts.append(f"- {m} ({c.get('name_th', m)}): {counts[m]} ชิ้น, {'รับ' if c.get('accepted', True) else 'ไม่รับ'}, "
                         f"ปลายทาง: {c.get('partner') or 'ยังไม่ระบุ'}, ข้อกำหนด: {c.get('rule') or '-'}")
            for v in (counts[m], c.get("price_per_kg") or 0):
                allowed.update(_fmt(v))
        allowed.update(_fmt(len(bags)) + _fmt(tot["est_kg"]) + _fmt(tot["est_value"]))
        for r in refs:
            allowed.update(_NUM.findall(f"{r['title']} {r['text']}"))
        gsys = (
            "คุณเขียนคำแนะนำการเตรียมของรีไซเคิลให้เจ้าหน้าที่อ่านให้ผู้สูงอายุฟังทางโทรศัพท์ ตอบเป็น JSON ตาม schema เท่านั้น\n"
            "ใช้ภาษาไทยง่าย ๆ ประโยคสั้น ๆ ไม่ใช้ศัพท์เทคนิค พูดเหมือนคุยกับผู้ใหญ่ที่เคารพ\n"
            "summary: สรุปคำขอ 2 ประโยค (กี่ถุง มีอะไรบ้าง) · items: วัสดุละ 1 ข้อ บอกวิธีเตรียม 1–2 ประโยค\n"
            "ห้ามสร้างตัวเลขใหม่ ห้ามคำนวณ ใช้เฉพาะตัวเลขในข้อมูลที่ให้ ห้ามแต่งข้อเท็จจริงนอกข้อมูลอ้างอิง")
        gtext = (f"คำพูดของสมาชิก: {text}\nจำนวนถุง: {len(bags)}\nวัสดุ:\n" + "\n".join(facts) +
                 ("\n\nข้อมูลอ้างอิง:\n" + "\n".join(f"- {r['title']}: {r['text']}" for r in refs) if refs else ""))
        if mode == "manual":
            note = "ไม่ได้ใช้ AI"
        else:
            g = provider.call("generate", Guidance, gsys, gtext, user_id=uid, trace_id=trace_id,
                              step="generate", summary="เขียนสรุปและคำแนะนำภาษาง่าย")
            if g["ok"]:
                p = g["parsed"]
                texts = [p.summary] + [i.advice for i in p.items]
                ok_nums = all(n.replace(",", "") in allowed or f"{float(n.replace(',', '')):g}" in allowed
                              for t in texts for n in _NUM.findall(t))
                if ok_nums:
                    advice_text, advice_items = p.summary, [i.model_dump() for i in p.items if i.material in ctx]
                    advice_src = _src(g)
                else:
                    note = "AI ใส่ตัวเลขที่ระบบไม่ได้ส่งให้ จึงใช้ข้อความแม่แบบแทน"
            else:
                note = "AI เขียนคำแนะนำไม่สำเร็จ: " + (g["error"] or "ไม่มี AI ที่ใช้ได้")
        if not advice_text:  # แม่แบบจากข้อมูลจริงของระบบ (ไม่ใช่ผลจาก AI)
            advice_src = "rules"
            advice_text = f"รับของรีไซเคิล {len(bags)} ถุง " + " ".join(
                f"{ctx.get(m, {}).get('name_th', m)} {counts[m]} ชิ้น" for m in used)
            advice_items = [{"material": m, "advice": (ctx.get(m, {}).get("rule") or "ล้างให้สะอาดและทำให้แห้งก่อนใส่ถุง")} for m in used]
        for it in advice_items:
            it["name_th"] = ctx.get(it["material"], {}).get("name_th", it["material"])
    ms = int((time.time() - t0) * 1000)
    if not bags:
        gsum = "ไม่มีรายการให้เขียนคำแนะนำ"
    else:
        gsum = (f"เขียนคำแนะนำ {len(advice_items)} วัสดุ" if advice_src not in ("rules", "manual") else f"ใช้ข้อความแม่แบบ {len(advice_items)} วัสดุ") + (f" · {note}" if note else "")
    _log("rules" if advice_src in ("rules", "manual") else model, "", "generate", ms, True, note, uid, trace_id, "generate", gsum)
    steps.append({"step": "generate", "model": model if advice_src in ("ai", "ai_local", "mock") else "", "ms": ms,
                  "summary": gsum, "mode": advice_src})

    member = None
    if member_id:
        member = db.one("SELECT id, display_name, phone, address, lat, lng FROM users WHERE id=? AND role='member'", (member_id,))
    return {
        "trace_id": trace_id, "mode": mode, "error": error, "steps": steps,
        "proposal": {"member_id": member["id"] if member else None, "bags": bags, "pickup_date": pickup_date,
                     "window_id": window_id, "address_hint": address_hint, **tot},
        "advice": {"text": advice_text, "items": advice_items, "source": advice_src, "note": note},
        "created_at": clock.now().isoformat(timespec="seconds"),
    }


def confirm(body: dict, staff: dict) -> dict:
    mid = body.get("member_id")
    member = db.one("SELECT * FROM users WHERE id=? AND role='member'", (mid,)) if mid else None
    if not member:
        raise AppError(400, "เลือกสมาชิกที่แจ้งรับแทนก่อนกดยืนยัน")
    if member["lat"] is None or member["lng"] is None:
        raise AppError(400, f"สมาชิก {member['display_name']} ยังไม่มีพิกัดบ้านในระบบ ให้สมาชิกปักหมุดในหน้าสมาชิกก่อน")
    mats = {m["code"]: m for m in catalog.materials()}
    bags = _clean_bags(body.get("bags"), mats)
    if not bags:
        raise AppError(400, "ยังไม่มีของในถุงเลย ใส่จำนวนอย่างน้อย 1 ชิ้นแล้วกดยืนยันอีกครั้ง")
    note = f"แจ้งรับแทนโดย {staff['display_name']} (เจ้าหน้าที่)"
    if body.get("note"):
        note += " · " + str(body["note"])[:150]
    res = pr.create(member, {
        "pickup_date": body.get("pickup_date"), "window_id": body.get("window_id"),
        "lat": member["lat"], "lng": member["lng"], "address": body.get("address") or member["address"],
        "bags": bags, "ai_mode": body.get("ai_mode") if body.get("ai_mode") in ("ai", "ai_local", "mock") else None,
        "trace_id": body.get("trace_id"), "note": note, "allow_training": False})
    db.kv_set(f"assisted:request:{res['id']}", {"by_user_id": staff["id"], "by_name": staff["display_name"],
                                                 "at": clock.now().isoformat(timespec="seconds")})
    try:
        from app.services import notify
        notify.push([member["id"]], "request_assisted", "เจ้าหน้าที่แจ้งรับให้แล้ว",
                    f"{staff['display_name']} แจ้งรับของให้คุณ คำขอ #{res['id']}", f"/member/requests/{res['id']}", request_id=res["id"])
    except Exception:
        pass
    return {**res, "member_id": member["id"], "entered_by": staff["display_name"]}


def entered_by(request_id: int) -> dict | None:
    return db.kv_get(f"assisted:request:{request_id}")
