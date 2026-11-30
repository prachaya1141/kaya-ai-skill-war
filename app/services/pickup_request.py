"""สูตรคำนวณคำขอรับของ (ฟังก์ชันบริสุทธิ์ ไม่แตะฐานข้อมูล)

ค่าตัวอย่าง (กก./ชิ้น ราคา) รับเข้ามาเป็นพารามิเตอร์ materials:
    {code: {"price_per_kg": float, "kg_per_piece": float, ...}}
ค่าที่มาจากเกณฑ์ผู้ดูแลรับเป็น criteria (dict) ไม่เขียนตัวเลขลงในโค้ดนี้
"""
import math
import secrets

# ตัวอักษรของ code6: ตัด 0 O 1 I ออก (เป็นชุดตัวอักษร ไม่ใช่ค่าตัวอย่างทางธุรกิจ)
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LEN = 6


def money(x: float) -> float:
    """ปัดครึ่งขึ้น 2 ตำแหน่ง"""
    return math.floor(x * 100 + 0.5) / 100


def bag_units(size: str, size_units: dict) -> int:
    """หน่วยของถุงตามขนาด (size_units เช่น {"S":..,"M":..,"L":..} มาจากค่าคงที่ของระบบ)"""
    if size not in size_units:
        raise ValueError(f"ขนาดถุงไม่ถูกต้อง: {size}")
    return int(size_units[size])


def request_units(bags: list[dict], size_units: dict) -> int:
    return sum(bag_units(b["size"], size_units) for b in bags)


def bag_est_kg(items: list[dict], materials: dict) -> float:
    """น้ำหนักประมาณ = จำนวนชิ้น × กก./ชิ้นของวัสดุ"""
    total = 0.0
    for it in items:
        m = materials.get(it["material"])
        if not m:
            continue
        total += max(0, int(it.get("count", 0))) * float(m["kg_per_piece"])
    return round(total, 3)


def bag_est_value(items: list[dict], materials: dict) -> float:
    """มูลค่า = น้ำหนักของแต่ละวัสดุ × ราคารับซื้อ (เฉพาะวัสดุที่รับ)"""
    total = 0.0
    for it in items:
        m = materials.get(it["material"])
        if not m or not m.get("accepted", 1):
            continue
        total += max(0, int(it.get("count", 0))) * float(m["kg_per_piece"]) * float(m["price_per_kg"])
    return money(total)


def request_totals(bags: list[dict], materials: dict, size_units: dict) -> dict:
    kg = sum(bag_est_kg(b.get("items", []), materials) for b in bags)
    value = sum(bag_est_value(b.get("items", []), materials) for b in bags)
    return {
        "units": request_units(bags, size_units),
        "est_kg": round(kg, 3),
        "est_value": money(value),
    }


def request_flags(bags: list[dict], est_kg: float, criteria: dict, ai_mode: str = "") -> list[str]:
    """ธงตอนสร้างคำขอ ตามเกณฑ์ผู้ดูแล

    criteria: min_kg, mixed_policy ("accept"|"flag"|"reject")
    bag: {"mixed": bool, "accepted": bool}
    """
    flags: list[str] = []
    min_kg = criteria.get("min_kg")
    if min_kg is not None and est_kg < float(min_kg):
        flags.append("below_min")
    if any(b.get("mixed") for b in bags) and criteria.get("mixed_policy", criteria.get("mixed_bag", "flag")) != "accept":
        flags.append("mixed")
    if any(b.get("accepted") is False for b in bags):
        flags.append("bag_rejected")
    if ai_mode == "mock":
        flags.append("mock_ai")
    return flags


def new_code6(rng=None) -> str:
    pick = (rng or secrets).choice
    return "".join(pick(CODE_ALPHABET) for _ in range(CODE_LEN))


def bag_letter(index: int) -> str:
    """0→A, 1→B, ... 25→Z, 26→AA"""
    s = ""
    n = index
    while True:
        s = chr(ord("A") + n % 26) + s
        n = n // 26 - 1
        if n < 0:
            return s


def bag_label(request_id: int, index: int) -> str:
    return f"{request_id}-{bag_letter(index)}"


def qr_text(request_id: int, code6: str) -> str:
    return f"YK1:{request_id}:{code6}"


def parse_qr(text: str) -> dict | None:
    """คืน {id, code} หรือ None ถ้ารูปแบบไม่ใช่ YK1"""
    parts = (text or "").strip().split(":")
    if len(parts) != 3 or parts[0] != "YK1" or not parts[1].isdigit():
        return None
    return {"id": int(parts[1]), "code": parts[2].upper()}


def is_past_window(date_iso: str, window_end_hhmm: str, today_iso: str, now_hhmm: str) -> bool:
    """ช่วงนัดผ่านไปแล้วหรือไม่ (เฉพาะวันนี้หรือวันที่ผ่านมา) เทียบสตริง ISO / HH:MM"""
    if date_iso < today_iso:
        return True
    if date_iso > today_iso:
        return False
    return window_end_hhmm <= now_hhmm


# ---------------------------------------------------------------------------
# ส่วนที่บันทึกฐานข้อมูล (W2 · A-flow)
# ---------------------------------------------------------------------------
def _loads(v, default):
    import json
    try:
        return json.loads(v) if v else default
    except Exception:
        return default


def _clean_bags(raw_bags: list[dict], materials: dict) -> list[dict]:
    from app.core.errors import AppError
    out = []
    for b in raw_bags:
        merged: dict[str, int] = {}
        for it in b.get("items") or []:
            mat, cnt = it.get("material"), int(it.get("count") or 0)
            if mat not in materials:
                raise AppError(400, f"ไม่รู้จักวัสดุ {mat} เลือกวัสดุจากรายการที่ให้ไว้")
            if cnt < 0 or cnt > 1000:
                raise AppError(400, "จำนวนชิ้นต้องอยู่ระหว่าง 0–1000")
            if cnt:
                merged[mat] = merged.get(mat, 0) + cnt
        if not merged:
            continue  # ถุงที่ไม่มีของ ไม่บันทึก
        out.append({**b, "items": [{"material": m, "count": n} for m, n in merged.items()]})
    if not out:
        raise AppError(400, "ยังไม่มีของในถุงเลย ใส่จำนวนอย่างน้อย 1 ชิ้นแล้วแจ้งรับอีกครั้ง")
    return out


def create(user: dict, body: dict) -> dict:
    """บันทึกคำขอ + ถุง แล้วตอบทันที งานจัดเส้นทาง/แจ้งเตือนทำเบื้องหลัง"""
    import json
    from datetime import timedelta
    from app.core import bg, clock, db, events
    from app.core.errors import AppError
    from app.domain import constants as C
    from app.services import catalog, notify

    mats = {m["code"]: m for m in catalog.materials()}
    crit = catalog.criteria()
    today = clock.today()
    try:
        d = body.get("pickup_date") or today.isoformat()
        day = type(today).fromisoformat(d)
    except ValueError:
        raise AppError(400, "รูปแบบวันที่ไม่ถูกต้อง ใช้ปี-เดือน-วัน เช่น 2569-11-30")
    if day < today or day > today + timedelta(days=C.PICKUP_DAYS_AHEAD):
        raise AppError(400, f"เลือกวันนัดรับได้ตั้งแต่วันนี้ถึงอีก {C.PICKUP_DAYS_AHEAD} วัน")
    win = next((w for w in C.WINDOWS if str(w["id"]) == str(body.get("window_id"))), None)
    if not win:
        raise AppError(400, "เลือกช่วงเวลานัดรับ 1 ช่วง")
    if crit.get("block_past_window") and is_past_window(day.isoformat(), win["end"], today.isoformat(), clock.now().strftime("%H:%M")):
        raise AppError(400, "ช่วงเวลานี้ผ่านไปแล้ว เลือกช่วงถัดไปหรือวันอื่น")
    lat, lng = body.get("lat"), body.get("lng")
    if lat is None or lng is None or not (-90 <= float(lat) <= 90 and -180 <= float(lng) <= 180):
        raise AppError(400, "ปักหมุดจุดรับบนแผนที่ก่อนแจ้งรับ")

    bags = _clean_bags(body.get("bags") or [], mats)
    if len(bags) > 26:
        raise AppError(400, "แจ้งรับได้ไม่เกิน 26 ถุงต่อคำขอ")
    for b in bags:
        b["size"] = b.get("size") or "M"
        b["mixed"] = bool(b.get("mixed")) or len(b["items"]) > 1
        b["accepted"] = not (b["mixed"] and crit.get("mixed_bag") == "reject")
    totals = request_totals(bags, mats, C.BAG_UNITS)
    if crit.get("below_min") == "reject" and totals["est_kg"] < float(crit.get("min_kg", 0)):
        raise AppError(400, f"น้ำหนักประมาณ {totals['est_kg']:.1f} กก. ต่ำกว่าขั้นต่ำ {crit['min_kg']} กก. เพิ่มของแล้วแจ้งรับใหม่")
    flags = request_flags(bags, totals["est_kg"], crit, body.get("ai_mode") or "")
    code6 = new_code6()
    now = clock.now().isoformat(timespec="seconds")
    photo_ids = [int(x) for x in (body.get("photo_ids") or []) if str(x).isdigit()]

    with db.tx():
        rid = db.run(
            "INSERT INTO requests(user_id,created_at,date,lat,lng,address,window_id,window_start,window_end,status,code6,units,est_kg,"
            "est_value,flags,allow_training,note,is_demo) VALUES(?,?,?,?,?,?,?,?,?,'pending',?,?,?,?,?,?,?,0)",
            (user["id"], now, day.isoformat(), float(lat), float(lng), (body.get("address") or user.get("address") or "").strip()[:300],
             win["id"], win["start"], win["end"], code6, totals["units"], totals["est_kg"], totals["est_value"],
             json.dumps(flags), 1 if body.get("allow_training") else 0, (body.get("note") or "")[:300] or None),
        )
        for i, b in enumerate(bags):
            letter = bag_letter(i)
            ai_items = b.get("ai_items")
            db.run(
                "INSERT INTO bags(request_id,letter,label,name,photo_id,box,container_type,size,mixed,count_mode,visibility,ai_items,items,est_kg,accepted) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (rid, letter, bag_label(rid, i), (b.get("name") or f"ถุง {letter}")[:60],
                 b.get("photo_id") if b.get("photo_id") in photo_ids else None,
                 json.dumps(b["box"]) if b.get("box") else None, b.get("container_type") or "bag", b["size"], int(b["mixed"]),
                 b.get("count_mode") or "exact", b.get("visibility") or "full",
                 json.dumps(ai_items) if ai_items is not None else None, json.dumps(b["items"]),
                 bag_est_kg(b["items"], mats), int(b["accepted"])),
            )
        for pid in photo_ids:
            db.run("UPDATE photos SET request_id=? WHERE id=? AND user_id=?", (rid, pid, user["id"]))
    if body.get("trace_id"):
        db.kv_set(f"trace:request:{rid}", str(body["trace_id"])[:64])

    events.publish("request_created", {"id": rid, "date": day.isoformat()})
    when = f"{clock.date_label(day)} {win['label']} น."
    notify.push([user["id"]], "request_received", "รับคำขอแล้ว", f"คำขอ #{rid} นัดรับ {when} ระบบกำลังจัดรถให้", f"/member/requests/{rid}", request_id=rid)
    notify.push(notify.admins(), "request_new", "มีคำขอรับของใหม่", f"#{rid} {user['display_name']} · {when}", "/admin/dispatch", request_id=rid)

    def _after():
        from app.ai import training
        from app.services import dispatch
        if body.get("allow_training"):
            try:
                training.collect_from_request(rid)
            except Exception:
                import traceback
                traceback.print_exc()
        dispatch.replan(f"คำขอใหม่ #{rid}", day.isoformat())
    bg.spawn(_after)
    return {"id": rid, "date": day.isoformat(), "code6": code6, "status": "pending", "flags": flags, **totals}


def _row(r: dict) -> dict:
    r = dict(r)
    r["flags"] = _loads(r.get("flags"), [])
    r["is_demo"] = bool(r.get("is_demo"))
    return r


def list_mine(user_id: int) -> list[dict]:
    from app.core import db
    rows = db.q("SELECT * FROM requests WHERE user_id=? ORDER BY date DESC, window_id DESC, id DESC", (user_id,))
    counts = {r["request_id"]: r["n"] for r in db.q(
        "SELECT request_id, COUNT(*) n FROM bags WHERE request_id IN (SELECT id FROM requests WHERE user_id=?) GROUP BY request_id", (user_id,))}
    out = []
    for r in rows:
        r = _row(r)
        r.pop("code6", None)
        r["bag_count"] = counts.get(r["id"], 0)
        out.append(r)
    return out


def detail(user: dict, rid: int) -> dict:
    from app.core import db
    from app.core.errors import AppError
    r = db.one("SELECT * FROM requests WHERE id=?", (rid,))
    if not r:
        raise AppError(404, "ไม่พบคำขอนี้ ตรวจเลขคำขออีกครั้ง")
    role = user["role"]
    owner = r["user_id"] == user["id"]
    if not (owner or role == "admin" or (role == "driver" and r["vehicle_id"] and r["vehicle_id"] == user.get("vehicle_id"))):
        raise AppError(403, "คำขอนี้ไม่ใช่ของคุณ เปิดดูได้เฉพาะคำขอของตัวเอง")
    out = _row(r)
    if role == "driver":
        out.pop("code6", None)
    bags = db.q("SELECT * FROM bags WHERE request_id=? ORDER BY id", (rid,))
    for b in bags:
        b["box"] = _loads(b.get("box"), None)
        b["items"] = _loads(b.get("items"), [])
        b["ai_items"] = _loads(b.get("ai_items"), None)
        b["mixed"] = bool(b.get("mixed"))
    out["bags"] = bags
    out["photo_ids"] = [p["id"] for p in db.q("SELECT id FROM photos WHERE request_id=? ORDER BY id", (rid,))]
    out["trace_id"] = db.kv_get(f"trace:request:{rid}")
    owner_row = db.one("SELECT display_name, member_type FROM users WHERE id=?", (r["user_id"],)) or {}
    out["member_name"] = owner_row.get("display_name")
    out["qr_text"] = qr_text(rid, r["code6"]) if role != "driver" else None
    if r.get("vehicle_id"):
        v = db.one("SELECT name, plate FROM vehicles WHERE id=?", (r["vehicle_id"],))
        out["vehicle"] = v
    return out


def qr_svg(user: dict, rid: int) -> bytes:
    import io
    import qrcode
    import qrcode.image.svg
    from app.core import db
    from app.core.errors import AppError
    r = db.one("SELECT user_id, code6 FROM requests WHERE id=?", (rid,))
    if not r:
        raise AppError(404, "ไม่พบคำขอนี้ ตรวจเลขคำขออีกครั้ง")
    if r["user_id"] != user["id"] and user["role"] != "admin":
        raise AppError(403, "QR นี้เป็นของสมาชิกเจ้าของคำขอเท่านั้น")
    img = qrcode.make(qr_text(rid, r["code6"]), image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue()
