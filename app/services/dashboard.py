"""ตัวประกอบข้อมูลแดชบอร์ดจัดรถ (บริสุทธิ์ ไม่แตะฐานข้อมูล) · W2 เติมส่วนอ่านฐานข้อมูล"""
import json

from app.core import clock, db
from app.core.errors import AppError
from app.services import dispatch

STATUS_TH = {"pending": "รอจัดรถ", "confirmed": "ยืนยันแล้ว", "picked": "รับแล้ว", "delivered": "ส่งแล้ว"}


def _flags(v):
    if isinstance(v, str):
        try:
            v = json.loads(v or "[]")
        except ValueError:
            v = []
    return list(v or [])


def build(plan, requests, vehicles, d):
    plan = plan or {}
    routes = plan.get("routes") or []
    vmap = {v["id"]: v for v in vehicles}
    stop_pos = {}
    lines, factory_pins = [], []
    for r in routes:
        color = r.get("color") or (vmap.get(r.get("vehicle_id")) or {}).get("color")
        stops = r.get("stops") or []
        for s in stops:
            stop_pos[s["id"]] = (r.get("vehicle_id"), s.get("seq"), s.get("eta"))
        pts = [[s["lat"], s["lng"]] for s in stops]
        if pts:
            lines.append({"vehicle_id": r.get("vehicle_id"), "points": pts, "color": color, "dashed": False, "kind": "pickup"})
        for dp in r.get("dropoffs") or []:
            factory_pins.append({"partner_id": dp.get("partner_id"), "name": dp.get("name"), "lat": dp.get("lat"),
                                 "lng": dp.get("lng"), "eta": dp.get("eta"), "kg": dp.get("kg"),
                                 "materials": dp.get("materials"), "vehicle_id": r.get("vehicle_id")})
            if pts and dp.get("lat") is not None:
                lines.append({"vehicle_id": r.get("vehicle_id"), "points": [pts[-1], [dp["lat"], dp["lng"]]],
                              "color": color, "dashed": True, "kind": "dropoff"})
    rows, review = [], []
    for q in requests:
        pos = stop_pos.get(q["id"])
        vid = q.get("vehicle_id") if q.get("vehicle_id") is not None else (pos[0] if pos else None)
        fl = _flags(q.get("flags"))
        row = {
            "id": q["id"], "date": q.get("date") or d,
            "window": f"{q.get('window_start', '')}–{q.get('window_end', '')}".strip("–"),
            "member": q.get("member_name") or q.get("display_name") or "",
            "bags": q.get("bags") if isinstance(q.get("bags"), int) else q.get("bag_count", 0),
            "kg": q.get("actual_kg") if q.get("actual_kg") is not None else q.get("est_kg"),
            "vehicle_id": vid, "vehicle_name": (vmap.get(vid) or {}).get("name"),
            "seq": q.get("seq") if q.get("seq") is not None else (pos[1] if pos else None),
            "eta": pos[2] if pos else None,
            "status": q.get("status"), "status_th": STATUS_TH.get(q.get("status"), q.get("status")),
            "flags": fl, "is_demo": bool(q.get("is_demo")),
        }
        rows.append(row)
        if fl:
            review.append({"request_id": q["id"], "member": row["member"], "flags": fl})
    rows.sort(key=lambda x: (x["vehicle_id"] is None, x["vehicle_id"] or 0, x["seq"] or 0, x["id"]))
    km = round(sum(r.get("km") or 0 for r in routes), 2)
    summary = {
        "stops": sum(len(r.get("stops") or []) for r in routes),
        "vehicles_used": sum(1 for r in routes if r.get("stops")),
        "vehicles_active": sum(1 for v in vehicles if v.get("active")),
        "km": km, "baseline_km": plan.get("baseline_km"), "saved_pct": plan.get("saved_pct"),
        "dropped": len(plan.get("dropped") or []),
    }
    return {"date": d, "summary": summary,
            "checks": plan.get("checks") or {"ok": True, "problems": [], "notes": []},
            "lines": lines, "factory_pins": factory_pins, "dropped": plan.get("dropped") or [],
            "requests": rows, "review": review}


# ---------- ส่วนอ่านฐานข้อมูล (W2) ----------
def _vehicles():
    return db.q("SELECT id,name,plate,capacity_units,color,active,inactive_reason FROM vehicles ORDER BY id")


def load(d=None):
    d = str(d or clock.today())
    plan = dispatch.latest_plan(d)
    vehicles = _vehicles()
    reqs = db.q(
        "SELECT r.*, u.display_name AS member_name, "
        "(SELECT COUNT(*) FROM bags b WHERE b.request_id=r.id) AS bag_count "
        "FROM requests r LEFT JOIN users u ON u.id=r.user_id WHERE r.date=? ORDER BY r.id", (d,))
    out = build(plan, reqs, vehicles, d)
    for r in out["requests"]:
        q = next((x for x in reqs if x["id"] == r["id"]), {})
        r["lat"], r["lng"], r["created_at"] = q.get("lat"), q.get("lng"), q.get("created_at")
    out["plan"] = plan
    out["has_plan"] = bool(plan)
    out["vehicles"] = [{**v, "active": bool(v["active"])} for v in vehicles]
    out["depot"] = None
    return out


def set_vehicle(vehicle_id, active, reason=""):
    v = db.one("SELECT * FROM vehicles WHERE id=?", (vehicle_id,))
    if not v:
        raise AppError(404, "ไม่พบรถคันนี้ ตรวจหมายเลขรถแล้วลองใหม่")
    db.run("UPDATE vehicles SET active=?, inactive_reason=? WHERE id=?",
           (1 if active else 0, None if active else (reason or "ผู้ดูแลปิดรถ"), vehicle_id))
    db.kv_set("data_version_vehicles", clock.now().isoformat())
    return {**v, "active": bool(active)}
