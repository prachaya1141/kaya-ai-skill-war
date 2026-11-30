"""ใบส่งของ: รวมของบนรถแยกตามปลายทาง ยืนยันจุด ชั่งรับเงิน การเงินของผู้ดูแล

ตัวเลขทั้งหมดคำนวณด้วยโค้ด (loads.py) ไม่ผ่าน AI
"""
import json
import math
import re
import secrets

from app.core import bg, clock, db, events
from app.core.errors import AppError
from app.domain import constants as C
from app.services import catalog, loads, notify

PAY_IDS = {p["id"] for p in C.PAY_METHODS}
_CODE_RE = re.compile(r"^\s*YKD1:(\d+):([A-Za-z0-9]{6})\s*$")


# ---------- ตัวช่วย ----------
def _new_code() -> str:
    return "".join(secrets.choice(C.CODE_ALPHABET) for _ in range(6))


def _materials() -> dict:
    return {m["code"]: m for m in db.q("SELECT * FROM materials")}


def _latest_prices(partner_id) -> dict:
    """ราคาที่คู่ค้าประกาศล่าสุดต่อวัสดุ {material: price}"""
    out = {}
    for r in db.q("SELECT material, price FROM partner_prices WHERE partner_id=? ORDER BY date ASC, id ASC", (partner_id,)):
        out[r["material"]] = r["price"]
    return out


def _dist_m(lat1, lng1, lat2, lng2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _bags_of(request_id) -> list[dict]:
    return db.q("SELECT items, actual_kg, found FROM bags WHERE request_id=?", (request_id,))


def _req_loads(request_id, mats) -> dict:
    """{partner_id: {material: kg}} ของคำขอเดียว"""
    return loads.loads_by_destination(_bags_of(request_id), mats)


def _flags(row) -> list:
    try:
        return json.loads(row.get("flags") or "[]")
    except ValueError:
        return []


def _items(dropoff_id) -> list[dict]:
    return db.q("SELECT material, load_kg, weighed_kg, price_per_kg, amount FROM dropoff_items WHERE dropoff_id=? ORDER BY id", (dropoff_id,))


def _request_ids(dropoff_id) -> list[int]:
    return [r["request_id"] for r in db.q("SELECT request_id FROM dropoff_requests WHERE dropoff_id=? ORDER BY request_id", (dropoff_id,))]


def _view(row, full=False) -> dict:
    """มุมมองของใบส่งของสำหรับ API (คนขับ/คู่ค้า/ผู้ดูแล)"""
    p = db.one("SELECT id,kind,name,address,lat,lng,phone FROM partners WHERE id=?", (row["partner_id"],)) or {}
    v = db.one("SELECT id,name,plate,color FROM vehicles WHERE id=?", (row["vehicle_id"],)) or {}
    items = _items(row["id"])
    prices = _latest_prices(row["partner_id"]) if row["status"] != "received" else {}
    for it in items:
        if row["status"] != "received":
            pr = prices.get(it["material"])
            it["price_per_kg"] = pr
            it["amount"] = loads.money(it["load_kg"] * pr) if pr is not None else 0.0
    est = loads.money(sum(float(i["amount"] or 0) for i in items)) if row["status"] != "received" else row["amount"]
    out = {
        "id": row["id"], "date": row["date"], "vehicle_id": row["vehicle_id"], "vehicle_name": v.get("name"), "plate": v.get("plate"),
        "partner_id": row["partner_id"], "partner_name": p.get("name"), "partner_kind": p.get("kind"),
        "lat": p.get("lat"), "lng": p.get("lng"), "address": p.get("address"),
        "status": row["status"], "code6": row["code6"], "load_kg": row["load_kg"], "weighed_kg": row["weighed_kg"],
        "est_amount": est, "amount": row["amount"], "pay_method": row["pay_method"], "pay_ref": row["pay_ref"],
        "confirmed_at": row["confirmed_at"], "confirm_dist_m": row["confirm_dist_m"], "received_at": row["received_at"],
        "partner_ack_at": row["partner_ack_at"], "flags": _flags(row), "is_demo": bool(row["is_demo"]),
        "items": items, "request_ids": _request_ids(row["id"]),
        "qr_text": f"YKD1:{row['id']}:{row['code6']}",
    }
    if full:
        out["requests"] = db.q(
            "SELECT r.id, r.address, r.status FROM requests r JOIN dropoff_requests dr ON dr.request_id=r.id WHERE dr.dropoff_id=? ORDER BY r.id",
            (row["id"],))
    return out


def _get(dropoff_id) -> dict:
    row = db.one("SELECT * FROM dropoffs WHERE id=?", (dropoff_id,))
    if not row:
        raise AppError(404, "ไม่พบใบส่งของนี้ กรุณารีเฟรชรายการแล้วลองใหม่")
    return row


def _driver_own(user, dropoff_id) -> dict:
    row = _get(dropoff_id)
    if not user.get("vehicle_id") or row["vehicle_id"] != user["vehicle_id"]:
        raise AppError(403, "ใบส่งของนี้ไม่ใช่ของรถคันของคุณ")
    return row


# ---------- sync ----------
def sync(vehicle_id, d) -> None:
    """สร้าง/อัปเดตใบส่งของของรถในวัน d จากคำขอที่รับแล้ว (picked) แยกตามปลายทาง
    ใบที่ received แล้วไม่แตะ: ของที่ส่งไปแล้วไม่ถูกนับซ้ำ"""
    d = str(d)
    new_ids = []
    with db.tx():
        mats = _materials()
        reqs = db.q("SELECT id FROM requests WHERE vehicle_id=? AND date=? AND status='picked' ORDER BY id", (vehicle_id, d))
        # ปลายทาง -> {material: kg}, ปลายทาง -> [request_id]
        want, want_req = {}, {}
        for r in reqs:
            for pid, ml in _req_loads(r["id"], mats).items():
                done = db.one("SELECT 1 x FROM dropoff_requests dr JOIN dropoffs o ON o.id=dr.dropoff_id "
                              "WHERE dr.request_id=? AND o.partner_id=? AND o.status='received'", (r["id"], pid))
                if done:
                    continue
                w = want.setdefault(pid, {})
                for m, kg in ml.items():
                    w[m] = round(w.get(m, 0.0) + kg, 3)
                want_req.setdefault(pid, []).append(r["id"])
        now = clock.now().isoformat(timespec="seconds")
        live = {o["partner_id"]: o for o in db.q(
            "SELECT * FROM dropoffs WHERE vehicle_id=? AND date=? AND status IN ('open','arrived')", (vehicle_id, d))}
        for pid, ml in want.items():
            total = round(sum(ml.values()), 3)
            o = live.pop(pid, None)
            if o:
                did = o["id"]
                db.run("UPDATE dropoffs SET load_kg=? WHERE id=?", (total, did))
                db.run("DELETE FROM dropoff_items WHERE dropoff_id=?", (did,))
                db.run("DELETE FROM dropoff_requests WHERE dropoff_id=?", (did,))
            else:
                did = db.run("INSERT INTO dropoffs(date,vehicle_id,partner_id,status,code6,created_at,load_kg,is_demo,flags) VALUES(?,?,?,?,?,?,?,0,'[]')",
                             (d, vehicle_id, pid, "open", _new_code(), now, total))
                new_ids.append((did, pid, total))
            for m, kg in ml.items():
                db.run("INSERT INTO dropoff_items(dropoff_id,material,load_kg) VALUES(?,?,?)", (did, m, kg))
            for rid in want_req[pid]:
                db.run("INSERT OR IGNORE INTO dropoff_requests(dropoff_id,request_id) VALUES(?,?)", (did, rid))
        for o in live.values():  # ปลายทางที่ไม่มีของเหลือแล้ว
            db.run("UPDATE dropoffs SET status='cancelled', note=? WHERE id=?", ("ไม่มีของเหลือสำหรับปลายทางนี้", o["id"]))
    for did, pid, total in new_ids:
        p = db.one("SELECT name FROM partners WHERE id=?", (pid,)) or {}
        v = db.one("SELECT plate FROM vehicles WHERE id=?", (vehicle_id,)) or {}
        notify.push(notify.partner_users(pid), "dropoff_incoming", "มีรถกำลังนำของมาส่ง",
                    f"รถ {v.get('plate', '')} มีของประมาณ {total:g} กก. จะนำมาส่งที่ {p.get('name', '')}",
                    "/partner", dropoff_id=did)
    if new_ids:
        events.publish("data_changed", {"what": "dropoffs"})


# ---------- คนขับ ----------
def driver_list(user, d=None) -> dict:
    d = str(d or clock.today())
    rows = db.q("SELECT * FROM dropoffs WHERE vehicle_id=? AND date=? AND status!='cancelled' ORDER BY id", (user.get("vehicle_id"), d))
    return {"date": d, "dropoffs": [_view(r) for r in rows]}


def driver_detail(user, dropoff_id) -> dict:
    return _view(_driver_own(user, dropoff_id), full=True)


def _parse_code(code, row) -> bool:
    code = (code or "").strip()
    m = _CODE_RE.match(code)
    if m:
        return int(m.group(1)) == row["id"] and m.group(2).upper() == row["code6"]
    if code.upper().startswith("YK"):
        return False
    return code.upper() == row["code6"]


def confirm(user, dropoff_id, code, lat=None, lng=None, simulated=False) -> dict:
    row = _driver_own(user, dropoff_id)
    if row["status"] in ("received", "cancelled"):
        raise AppError(409, "ใบส่งของนี้ปิดแล้ว ไม่ต้องยืนยันจุดอีก")
    if not _parse_code(code, row):
        raise AppError(400, "QR หรือรหัสไม่ตรงกับใบส่งของนี้ กรุณาสแกน QR ของปลายทางนี้ หรือขอรหัส 6 ตัวจากคู่ค้าอีกครั้ง")
    if row["status"] == "arrived":
        return _view(row, full=True)
    p = db.one("SELECT name,lat,lng FROM partners WHERE id=?", (row["partner_id"],))
    if lat is None or lng is None:
        if not simulated:
            raise AppError(400, "ไม่พบตำแหน่งของคุณ กรุณาเปิดตำแหน่งในเครื่อง หรือใช้ตำแหน่งจำลอง")
        dist = 0.0
    else:
        dist = round(_dist_m(float(lat), float(lng), p["lat"], p["lng"]), 1)
    crit = catalog.criteria()
    max_m = float(crit.get("scan_max_m") or loads.SCAN_FAR_M)
    if dist > max_m and crit.get("scan_far") == "block":
        raise AppError(400, f"คุณอยู่ห่างจากปลายทาง {dist:.0f} ม. (เกิน {max_m:.0f} ม.) กรุณาเดินทางไปถึงจุดส่งก่อนยืนยัน")
    db.run("UPDATE dropoffs SET status='arrived', confirmed_at=?, confirm_dist_m=? WHERE id=?",
           (clock.now().isoformat(timespec="seconds"), dist, row["id"]))
    notify.push(notify.partner_users(row["partner_id"]), "dropoff_arrived", "รถมาถึงแล้ว",
                f"รถ {(db.one('SELECT plate FROM vehicles WHERE id=?', (row['vehicle_id'],)) or {}).get('plate', '')} ถึง {p['name']} แล้ว รอชั่งน้ำหนัก",
                "/partner", dropoff_id=row["id"])
    events.publish("data_changed", {"what": "dropoffs"})
    return _view(_get(row["id"]), full=True)


def receive(user, dropoff_id, items, pay_method, pay_ref="") -> dict:
    row = _driver_own(user, dropoff_id)
    if row["status"] == "received":
        raise AppError(409, "ใบส่งของนี้บันทึกรับของแล้ว")
    if row["status"] != "arrived":
        raise AppError(409, "ต้องยืนยันจุดส่งด้วย QR หรือรหัสก่อน จึงจะบันทึกน้ำหนักและรับเงินได้")
    if pay_method not in PAY_IDS:
        raise AppError(400, "วิธีรับเงินไม่ถูกต้อง เลือกเงินสด โอน หรือวางบิล")
    have = {i["material"]: i for i in _items(row["id"])}
    weighed = {}
    for it in items or []:
        m = it.get("material")
        try:
            kg = float(it.get("weighed_kg"))
        except (TypeError, ValueError):
            raise AppError(400, "น้ำหนักที่ชั่งต้องเป็นตัวเลข")
        if m not in have:
            raise AppError(400, f"วัสดุ {m} ไม่อยู่ในใบส่งของนี้")
        if kg < 0:
            raise AppError(400, "น้ำหนักที่ชั่งติดลบไม่ได้")
        weighed[m] = round(weighed.get(m, 0.0) + kg, 3)
    missing = [m for m in have if m not in weighed]
    if missing:
        raise AppError(400, "กรุณากรอกน้ำหนักที่ชั่งให้ครบทุกวัสดุ (ไม่มีให้ใส่ 0): " + ", ".join(missing))
    prices = _latest_prices(row["partner_id"])
    calc = loads.dropoff_amount([{"material": m, "weighed_kg": kg} for m, kg in weighed.items()], prices)
    load_by_m = {m: i["load_kg"] for m, i in have.items()}
    crit = catalog.criteria()
    flags = loads.dropoff_flags(load_by_m, weighed, prices, pay_method, row["confirm_dist_m"],
                                float(crit.get("scan_max_m") or loads.SCAN_FAR_M))
    now = clock.now().isoformat(timespec="seconds")
    delivered = []
    with db.tx():
        cur = db.one("SELECT status FROM dropoffs WHERE id=?", (row["id"],))
        if cur["status"] != "arrived":
            raise AppError(409, "ใบส่งของนี้เปลี่ยนสถานะแล้ว กรุณารีเฟรช")
        for ln in calc["items"]:
            db.run("UPDATE dropoff_items SET weighed_kg=?, price_per_kg=?, amount=? WHERE dropoff_id=? AND material=?",
                   (ln["weighed_kg"], ln["price_per_kg"], ln["amount"], row["id"], ln["material"]))
        db.run("UPDATE dropoffs SET status='received', received_at=?, weighed_kg=?, amount=?, pay_method=?, pay_ref=?, flags=? WHERE id=?",
               (now, round(sum(weighed.values()), 3), calc["amount"], pay_method, (pay_ref or "").strip(),
                json.dumps(flags), row["id"]))
        delivered = _mark_delivered(row["id"], now)
    _after_receive(row, calc["amount"], flags, delivered)
    return _view(_get(row["id"]), full=True)


def _mark_delivered(dropoff_id, now) -> list[int]:
    """คำขอเป็น delivered เมื่อทุกปลายทางของคำขอนั้นมีใบ received ที่ผูกอยู่"""
    mats = _materials()
    out = []
    for rid in _request_ids(dropoff_id):
        r = db.one("SELECT status FROM requests WHERE id=?", (rid,))
        if not r or r["status"] != "picked":
            continue
        need = set(_req_loads(rid, mats))
        got = {x["partner_id"] for x in db.q(
            "SELECT o.partner_id FROM dropoff_requests dr JOIN dropoffs o ON o.id=dr.dropoff_id "
            "WHERE dr.request_id=? AND o.status='received'", (rid,))}
        if need <= got:
            db.run("UPDATE requests SET status='delivered', delivered_at=? WHERE id=?", (now, rid))
            out.append(rid)
    return out


def _after_receive(row, amount, flags, delivered):
    p = db.one("SELECT name FROM partners WHERE id=?", (row["partner_id"],)) or {}
    notify.push(notify.partner_users(row["partner_id"]), "dropoff_received", "รับของแล้ว กรุณายืนยันยอด",
                f"ยอดจ่าย {amount:,.2f} บาท กรุณายืนยันยอดในพอร์ทัล", "/partner", dropoff_id=row["id"])
    extra = ""
    if flags:
        extra = " (มีธง: " + ", ".join(flags) + ")"
    notify.push(notify.admins(), "dropoff_paid", "รับเงินจากปลายทางแล้ว",
                f"{p.get('name', '')} {amount:,.2f} บาท{extra}", "/admin", dropoff_id=row["id"])
    for rid in delivered:
        u = db.one("SELECT user_id FROM requests WHERE id=?", (rid,))
        if u:
            notify.push([u["user_id"]], "request_delivered", "ของของคุณส่งถึงปลายทางแล้ว",
                        f"คำขอ #{rid} ส่งถึงโรงงาน/ร้านรับซื้อเรียบร้อย", f"/member/requests/{rid}", request_id=rid)
        events.publish("request_updated", {"id": rid})
    events.publish("data_changed", {"what": "dropoffs"})
    bg.spawn(_replan, row["date"])


def _replan(d):
    from app.services import dispatch
    dispatch.replan("dropoff_received", d, False)


# ---------- ทางสำรอง ----------
def deliver(user, d=None) -> dict:
    """ส่งทั้งหมดที่ศูนย์คัดแยก: คำขอที่รับแล้วของรถเป็น delivered, ยกเลิกใบที่ค้าง ไม่มีการรับเงิน"""
    d = str(d or clock.today())
    vid = user.get("vehicle_id")
    now = clock.now().isoformat(timespec="seconds")
    with db.tx():
        ids = [r["id"] for r in db.q("SELECT id FROM requests WHERE vehicle_id=? AND date=? AND status='picked'", (vid, d))]
        for rid in ids:
            db.run("UPDATE requests SET status='delivered', delivered_at=? WHERE id=?", (now, rid))
        cancelled = db.q("SELECT id FROM dropoffs WHERE vehicle_id=? AND date=? AND status IN ('open','arrived')", (vid, d))
        for o in cancelled:
            db.run("UPDATE dropoffs SET status='cancelled', note=? WHERE id=?", ("ส่งที่ศูนย์คัดแยก (ไม่มีการรับเงิน)", o["id"]))
    for rid in ids:
        u = db.one("SELECT user_id FROM requests WHERE id=?", (rid,))
        if u:
            notify.push([u["user_id"]], "request_delivered", "ของของคุณถึงศูนย์คัดแยกแล้ว",
                        f"คำขอ #{rid} ส่งถึงศูนย์คัดแยกเรียบร้อย", f"/member/requests/{rid}", request_id=rid)
        events.publish("request_updated", {"id": rid})
    events.publish("data_changed", {"what": "dropoffs"})
    return {"delivered": len(ids), "cancelled_dropoffs": len(cancelled)}


# ---------- คู่ค้า ----------
def _partner_own(user, dropoff_id) -> dict:
    row = _get(dropoff_id)
    if not user.get("partner_id") or row["partner_id"] != user["partner_id"]:
        raise AppError(403, "ใบส่งของนี้ไม่ใช่ของกิจการของคุณ")
    return row


def partner_me(user, d=None) -> dict:
    d = str(d or clock.today())
    pid = user.get("partner_id")
    p = db.one("SELECT id,kind,name,contact,phone,email,address,lat,lng,materials FROM partners WHERE id=?", (pid,))
    if not p:
        raise AppError(404, "ไม่พบข้อมูลกิจการของบัญชีนี้ กรุณาติดต่อผู้ดูแล")
    p["materials"] = json.loads(p["materials"] or "[]")
    incoming = db.q("SELECT * FROM dropoffs WHERE partner_id=? AND date=? AND status IN ('open','arrived') ORDER BY id", (pid, d))
    receipts = db.q("SELECT * FROM dropoffs WHERE partner_id=? AND status='received' ORDER BY received_at DESC, id DESC LIMIT 30", (pid,))
    return {"partner": p, "date": d, "incoming": [_view(r) for r in incoming], "receipts": [_view(r) for r in receipts],
            "prices": _latest_prices(pid)}


def partner_ack(user, dropoff_id) -> dict:
    row = _partner_own(user, dropoff_id)
    if row["status"] != "received":
        raise AppError(409, "ยังยืนยันยอดไม่ได้ เพราะคนขับยังไม่ได้บันทึกรับของ")
    if not row["partner_ack_at"]:
        db.run("UPDATE dropoffs SET partner_ack_at=? WHERE id=?", (clock.now().isoformat(timespec="seconds"), row["id"]))
        notify.push(notify.drivers_of(row["vehicle_id"]) + notify.admins(), "dropoff_ack", "คู่ค้ายืนยันยอดแล้ว",
                    f"{(db.one('SELECT name FROM partners WHERE id=?', (row['partner_id'],)) or {}).get('name', '')} ยืนยันยอด {row['amount']:,.2f} บาท",
                    f"/driver/drop/{row['id']}", dropoff_id=row["id"])
        events.publish("data_changed", {"what": "dropoffs"})
    return _view(_get(row["id"]), full=True)


def partner_qr(user, dropoff_id) -> bytes:
    import io
    import qrcode
    import qrcode.image.svg
    row = _partner_own(user, dropoff_id)
    img = qrcode.make(f"YKD1:{row['id']}:{row['code6']}", image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue()


# ---------- การเงิน (ผู้ดูแล) ----------
def finance(d=None) -> dict:
    d = str(d or clock.today())
    mats = _materials()
    rows = db.q("SELECT * FROM dropoffs WHERE date=? AND status!='cancelled' ORDER BY id", (d,))
    sums, views = [], []
    values = {}
    for r in rows:
        v = _view(r)
        views.append(v)
        sums.append({"status": r["status"], "amount": r["amount"], "load_kg": r["load_kg"], "request_ids": v["request_ids"]})
        if r["status"] == "received":
            got = {i["material"] for i in v["items"]}
            for rid in v["request_ids"]:
                # มูลค่าจ่ายสมาชิกของวัสดุที่ส่งมอบแล้วในใบที่รับแล้ว (นับวัสดุละครั้งต่อคำขอ)
                seen = values.setdefault(rid, set())
                for m in got:
                    seen.add(m)
    member_values = {}
    for rid, ms in values.items():
        split = loads.split_actual_kg(_bags_of(rid), mats)
        member_values[rid] = sum(kg * float(mats[m]["price_per_kg"] or 0) for m, kg in split.items() if m in ms)
    s = loads.finance_summary(sums, member_values)
    return {"date": d, **s, "dropoffs": views}
