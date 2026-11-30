"""ตรรกะฝั่งคนขับรับของ: รายการงาน ยืนยันจุดด้วย QR/รหัส ตรวจรับรายถุง รับทราบงานใหม่"""
import json
import math

from app.core import bg, clock, db, events
from app.core.errors import AppError
from app.services import catalog, dispatch, dropoff, notify
from app.services import pickup_request as PR
from app.ai import training


def _vehicle(user: dict) -> int:
    if not user.get("vehicle_id"):
        raise AppError(403, "บัญชีคนขับนี้ยังไม่ได้ผูกกับรถ กรุณาแจ้งผู้ดูแลให้กำหนดรถ")
    return int(user["vehicle_id"])


def _own(user: dict, rid: int) -> dict:
    r = db.one("SELECT * FROM requests WHERE id=?", (rid,))
    if not r:
        raise AppError(404, f"ไม่พบคำขอ #{rid} กรุณาตรวจเลขคำขออีกครั้ง")
    if r["vehicle_id"] != _vehicle(user):
        raise AppError(403, f"คำขอ #{rid} ไม่ใช่งานของรถคุณ")
    return r


def _bags(rid: int) -> list[dict]:
    rows = db.q("SELECT * FROM bags WHERE request_id=? ORDER BY letter", (rid,))
    for b in rows:
        b["items"] = json.loads(b["items"] or "[]")
        b["ai_items"] = json.loads(b["ai_items"]) if b.get("ai_items") else None
    return rows


def _stop(r: dict, vid: int) -> dict:
    bags = db.q("SELECT letter,label,size,found,mismatch,actual_kg FROM bags WHERE request_id=? ORDER BY letter", (r["id"],))
    u = db.one("SELECT display_name,phone FROM users WHERE id=?", (r["user_id"],)) or {}
    return {
        "id": r["id"], "seq": r["seq"], "eta_min": r["eta_min"], "status": r["status"],
        "date": r["date"], "date_label": clock.date_label(r["date"]),
        "window_id": r["window_id"], "window_start": r["window_start"], "window_end": r["window_end"],
        "lat": r["lat"], "lng": r["lng"], "address": r["address"],
        "units": r["units"], "est_kg": r["est_kg"], "actual_kg": r["actual_kg"], "points": r["points"],
        "flags": json.loads(r["flags"] or "[]"), "bag_count": len(bags), "bags": bags,
        "member_name": u.get("display_name"), "is_demo": bool(r["is_demo"]),
        "is_new": r["status"] == "pending" and r["driver_ack_vehicle"] != vid,
    }


def route(user: dict, date: str | None = None) -> dict:
    vid = _vehicle(user)
    date = date or clock.today().isoformat()
    rows = db.q("SELECT * FROM requests WHERE vehicle_id=? AND date=? ORDER BY seq IS NULL, seq, window_start, id", (vid, date))
    stops = [_stop(r, vid) for r in rows]
    dates = []
    for d in catalog.dates():
        n = db.one("SELECT COUNT(*) c, SUM(status='pending' AND IFNULL(driver_ack_vehicle,0)!=?) n FROM requests "
                   "WHERE vehicle_id=? AND date=?", (vid, vid, d["date"]))
        dates.append({"date": d["date"], "label": d["label"], "count": n["c"] or 0, "new_count": int(n["n"] or 0)})
    plan = dispatch.latest_plan(date)
    mine = next((x for x in (plan or {}).get("routes", []) if x.get("vehicle_id") == vid), None)
    vehicle = db.one("SELECT id,name,plate,color,active FROM vehicles WHERE id=?", (vid,))
    return {"date": date, "date_label": clock.date_label(date), "vehicle": vehicle, "stops": stops, "dates": dates,
            "new_count": sum(1 for s in stops if s["is_new"]), "plan": mine}


def stop_detail(user: dict, rid: int) -> dict:
    r = _own(user, rid)
    vid = _vehicle(user)
    s = _stop(r, vid)
    if s["is_new"]:  # เปิดดู = รับทราบ
        db.run("UPDATE requests SET driver_ack_vehicle=? WHERE id=?", (vid, rid))
        s["is_new"] = False
    s["bags"] = _bags(rid)
    s["note"] = r["note"]
    s["confirmed_at"] = r["confirmed_at"]
    s["confirm_dist_m"] = r["confirm_dist_m"]
    s["member_phone"] = (db.one("SELECT phone FROM users WHERE id=?", (r["user_id"],)) or {}).get("phone")
    return s


def _dist_m(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(a))


def _check_day(r: dict) -> None:
    if r["date"] > clock.today().isoformat():
        raise AppError(409, f"คำขอ #{r['id']} นัดรับวันที่ {clock.date_label(r['date'])} ยังไม่ถึงวันนัด ยืนยันจุดหรือรับของได้เมื่อถึงวันนัดเท่านั้น")


def confirm(user: dict, rid: int, code: str, lat, lng, simulated_position: str | None = None) -> dict:
    r = _own(user, rid)
    _check_day(r)
    if r["status"] != "pending":
        raise AppError(409, f"คำขอ #{rid} ยืนยันจุดไปแล้ว (สถานะ {r['status']})")
    text = (code or "").strip()
    qr = PR.parse_qr(text)
    if qr:
        if qr["id"] != rid:
            raise AppError(422, f"QR นี้เป็นของคำขอ #{qr['id']} ไม่ใช่คำขอ #{rid} กรุณาสแกน QR ของจุดที่ถึง")
        entered = qr["code"]
    else:
        entered = text.upper()
        if not entered:
            raise AppError(422, "กรุณาสแกน QR หรือพิมพ์รหัส 6 ตัวของสมาชิก")
    if entered != (r["code6"] or "").upper():
        other = db.one("SELECT id FROM requests WHERE vehicle_id=? AND code6=? AND id!=?", (r["vehicle_id"], entered, rid))
        if other:
            raise AppError(422, f"รหัสนี้เป็นของคำขอ #{other['id']} ไม่ใช่คำขอ #{rid} กรุณาตรวจจุดที่ถึงอีกครั้ง")
        raise AppError(422, "รหัสไม่ถูกต้อง กรุณาตรวจรหัส 6 ตัวหรือสแกน QR ใหม่")
    crit = catalog.criteria()
    flags = json.loads(r["flags"] or "[]")
    dist = None
    if lat is None or lng is None:
        if "scan_no_gps" not in flags:
            flags.append("scan_no_gps")
    else:
        dist = round(_dist_m(float(lat), float(lng), r["lat"], r["lng"]), 1)
        if dist > float(crit["scan_max_m"]):
            if crit.get("scan_far") == "block":
                raise AppError(422, f"ตำแหน่งห่างจากหมุด {dist:.0f} ม. เกินเกณฑ์ {crit['scan_max_m']} ม. กรุณาเข้าใกล้จุดรับแล้วสแกนใหม่")
            if "scan_far" not in flags:
                flags.append("scan_far")
    now = clock.now().isoformat(timespec="seconds")
    with db.tx() as c:
        cur = c.execute("UPDATE requests SET status='confirmed', confirmed_at=?, confirm_dist_m=?, flags=?, driver_ack_vehicle=? "
                        "WHERE id=? AND status='pending'", (now, dist, json.dumps(flags), r["vehicle_id"], rid))
        if cur.rowcount != 1:
            raise AppError(409, f"คำขอ #{rid} ถูกยืนยันไปแล้ว")
    notify.push([r["user_id"]], "driver_arrived", "คนขับถึงจุดรับแล้ว",
                f"คำขอ #{rid} · {clock.date_label(r['date'])} {r['window_start']}–{r['window_end']} คนขับถึงจุดรับแล้ว",
                f"/member/requests/{rid}", request_id=rid)
    events.publish("request_updated", {"id": rid})
    return {"ok": True, "id": rid, "status": "confirmed", "confirm_dist_m": dist, "flags": flags}


def pickup(user: dict, rid: int, bags_in: list[dict], actual_kg=None) -> dict:
    r = _own(user, rid)
    _check_day(r)
    if r["status"] == "pending":
        raise AppError(409, f"คำขอ #{rid} ยังไม่ได้ยืนยันจุด กรุณาสแกน QR หรือพิมพ์รหัสของสมาชิกก่อนรับของ")
    if r["status"] != "confirmed":
        raise AppError(409, f"คำขอ #{rid} ตรวจรับไปแล้ว (สถานะ {r['status']})")
    crit = catalog.criteria()
    bags = db.q("SELECT id,letter FROM bags WHERE request_id=?", (rid,))
    given = {int(b.get("id", -1)): b for b in (bags_in or [])}
    missing = [b["letter"] for b in bags if b["id"] not in given]
    if missing:
        raise AppError(422, f"ต้องตรวจครบทุกถุง ยังไม่ได้ตรวจถุง {', '.join(missing)}")
    rows, total, found_n = [], 0.0, 0
    for b in bags:
        g = given[b["id"]]
        found = bool(g.get("found"))
        kg = float(g.get("actual_kg") or 0) if found else 0.0
        if kg < 0:
            raise AppError(422, f"น้ำหนักถุง {b['letter']} ต้องไม่ติดลบ")
        if found and kg <= 0:
            raise AppError(422, f"ถุง {b['letter']} พบแล้ว กรุณาใส่น้ำหนักจริงที่ชั่งได้")
        found_n += found
        total += kg
        rows.append((1 if found else 0, 1 if found and g.get("mismatch") else 0, kg, b["id"]))
    if found_n == 0:
        raise AppError(422, "ไม่พบถุงเลย รับของไม่ได้ กรุณาแจ้งผู้ดูแลหรือติดต่อสมาชิก")
    if found_n < len(bags) and not crit.get("allow_partial", True):
        raise AppError(422, "เกณฑ์ของผู้ดูแลไม่อนุญาตให้รับบางส่วน กรุณาตรวจหาถุงที่ขาดให้ครบ")
    total = round(total, 3)
    flags = json.loads(r["flags"] or "[]")
    for f, cond in (("partial", found_n < len(bags)), ("mismatch", any(x[1] for x in rows)),
                    ("weight_diff", bool(r["est_kg"]) and abs(total - r["est_kg"]) / r["est_kg"] * 100 > float(crit["weight_diff_pct"]))):
        if cond and f not in flags:
            flags.append(f)
    points = PR.money(total * float(crit["points_per_kg"]))
    now = clock.now().isoformat(timespec="seconds")
    with db.tx() as c:
        cur = c.execute("UPDATE requests SET status='picked', picked_at=?, actual_kg=?, points=?, flags=? WHERE id=? AND status='confirmed'",
                        (now, total, points, json.dumps(flags), rid))
        if cur.rowcount != 1:
            raise AppError(409, f"คำขอ #{rid} ตรวจรับไปแล้ว")
        for found, mism, kg, bid in rows:
            c.execute("UPDATE bags SET found=?, mismatch=?, actual_kg=? WHERE id=?", (found, mism, kg, bid))
        c.execute("UPDATE users SET points=IFNULL(points,0)+? WHERE id=?", (points, r["user_id"]))
    training.mark_verified(rid)
    vid, d = r["vehicle_id"], r["date"]

    def after():
        dropoff.sync(vid, d)
        dispatch.replan("picked", d, notify_drivers=False)
    bg.spawn(after)
    notify.push([r["user_id"]], "picked", "รับของแล้ว",
                f"คำขอ #{rid} รับของแล้ว {total:g} กก. ได้ {points:g} แต้ม", f"/member/requests/{rid}", request_id=rid)
    events.publish("request_updated", {"id": rid})
    return {"ok": True, "id": rid, "status": "picked", "actual_kg": total, "points": points, "flags": flags}


def ack(user: dict, rid: int) -> dict:
    r = _own(user, rid)
    db.run("UPDATE requests SET driver_ack_vehicle=? WHERE id=?", (_vehicle(user), r["id"]))
    return {"ok": True}


def ack_all(user: dict, date: str | None = None) -> dict:
    vid = _vehicle(user)
    date = date or clock.today().isoformat()
    with db.LOCK:
        n = db.conn().execute("UPDATE requests SET driver_ack_vehicle=? WHERE vehicle_id=? AND date=? AND IFNULL(driver_ack_vehicle,0)!=?",
                              (vid, vid, date, vid)).rowcount
    return {"ok": True, "acked": n}
