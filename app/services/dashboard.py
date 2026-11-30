"""ตัวประกอบข้อมูลแดชบอร์ดจัดรถ (บริสุทธิ์ ไม่แตะฐานข้อมูล) · W2 เติมส่วนอ่านฐานข้อมูล"""
import json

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
