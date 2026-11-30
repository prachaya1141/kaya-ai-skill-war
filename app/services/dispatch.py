"""จัดเส้นทางรายวัน: อ่านคำขอของวันนั้น → planner (OR-Tools) → ต่อช่วงส่งของ → บันทึกแผน + แจ้งคนขับ

- replan ของวันเดียวกันที่ถูกเรียกซ้อนกันจะรอคิว (lock ต่อวัน) ไม่คิดพร้อมกัน
- ถ้า kv data_version เปลี่ยนระหว่างคิด (มี reset) ทิ้งผล ไม่บันทึก ไม่แจ้งเตือน
- ตัวเลขทั้งหมดมาจาก planner/โค้ด ไม่ใช้ AI
"""
import atexit
import json
import logging
import sys
import threading
from datetime import date

from app.core import clock, db, events
from app.domain import constants as C
from app.domain import sample_config as S
from app.services import loads, notify, planner

log = logging.getLogger("khaya.dispatch")

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()
_arrivals: dict[str, int] = {}  # ครั้งที่เรียก replan ของวันนั้น (ใช้รวมคำขอที่ซ้อนกัน)
_started: dict[str, int] = {}   # จำนวนครั้งที่เรียกที่ถูกนับรวมแล้ว ณ ตอนเริ่มคิดล่าสุด
_closing = False


def _mark_closing():
    global _closing
    _closing = True


atexit.register(_mark_closing)
try:  # ตัว executor ของ concurrent.futures ปิดตัวผ่าน hook นี้ซึ่งทำงานก่อน atexit จึงตั้งธงให้ทันก่อน
    threading._register_atexit(_mark_closing)
except Exception:
    pass

TIME_LIMIT_TODAY_S = 3
TIME_LIMIT_AHEAD_S = 1
TIME_LIMIT_QUICK_S = 1  # คำขอใหม่/รับของ: ตอบให้ทันก่อน (คนขับรอเห็นงาน) ปุ่มจัดใหม่ของผู้ดูแลใช้เวลาเต็ม
NOTIFY_MAX_SEPARATE = 3


def _lock_for(d: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(d, threading.Lock())


def _version() -> int:
    return int(db.kv_get("data_version", 0) or 0)


def _json(v, default):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return default
    return v if v is not None else default


def latest_plan(d=None):
    d = str(d or clock.today())
    r = db.one("SELECT plan FROM plans WHERE date=? ORDER BY id DESC LIMIT 1", (d,))
    return json.loads(r["plan"]) if r else None


def _bag_items(bag):
    return _json(bag.get("items"), []) or []


def _partner_loads(mats, picked_bags_by_vehicle, planned_bags_by_vehicle):
    """{vehicle_id: {partner_id: {kg, materials}}} จากของที่รับแล้ว (น้ำหนักจริง) + ของที่จะรับตามแผน (น้ำหนักประมาณ)"""
    out = {}

    def add(vid, pid, material, kg):
        if not pid or kg <= 0:
            return
        slot = out.setdefault(vid, {}).setdefault(pid, {"kg": 0.0, "materials": []})
        slot["kg"] += kg
        if material not in slot["materials"]:
            slot["materials"].append(material)

    for vid, bags in picked_bags_by_vehicle.items():
        for dest, by_mat in loads.loads_by_destination(bags, mats).items():
            for m, kg in by_mat.items():
                add(vid, dest, m, kg)
    for vid, bags in planned_bags_by_vehicle.items():
        for bag in bags:
            for it in _bag_items(bag):
                m = it.get("material")
                info = mats.get(m) or {}
                add(vid, info.get("factory"), m, float(it.get("count") or 0) * float(info.get("kg_per_piece") or 0))
    return out


def _compute(d: str, quick: bool = False):
    """อ่านข้อมูลและคิดแผน (ยังไม่บันทึก) คืน (plan, stops_by_id) หรือ None ถ้าไม่มีอะไรให้จัด"""
    reqs = db.q("SELECT * FROM requests WHERE date=? AND status IN ('pending','confirmed') ORDER BY id", (d,))
    vehicles = db.q("SELECT id,name,color,capacity_units FROM vehicles WHERE active=1 ORDER BY id")
    stops = []
    for r in reqs:
        s = {"id": r["id"], "lat": r["lat"], "lng": r["lng"], "units": int(r["units"] or 1),
             "est_kg": r["est_kg"] or 0, "window_id": r["window_id"]}
        if r["status"] == "confirmed" and r["vehicle_id"]:
            s["locked_vehicle"] = r["vehicle_id"]
        elif r.get("driver_ack_vehicle"):
            # คนขับรับทราบงานแล้ว: คงไว้ที่รถคันเดิม (ถ้ารถถูกปิด planner ปล่อยให้จัดใหม่ได้)
            s["locked_vehicle"] = r["driver_ack_vehicle"]
        stops.append(s)

    limit = TIME_LIMIT_TODAY_S if d == str(clock.today()) else TIME_LIMIT_AHEAD_S
    if quick:
        limit = min(limit, TIME_LIMIT_QUICK_S)
    plan = planner.solve_in_process(stops, vehicles, S.DEPOT, C.WINDOWS, C.SHIFT_START, C.SHIFT_END,
                                    None, limit)

    # ของบนรถ: รับแล้วยังไม่ส่ง + ที่จะรับตามแผน
    mats = {m["code"]: m for m in db.q("SELECT code,kg_per_piece,factory FROM materials")}
    partners = {p["id"]: p for p in db.q("SELECT id,name,lat,lng FROM partners")}
    picked = {}
    for r in db.q("SELECT id,vehicle_id FROM requests WHERE date=? AND status='picked' AND vehicle_id IS NOT NULL", (d,)):
        picked.setdefault(r["vehicle_id"], []).extend(db.q("SELECT * FROM bags WHERE request_id=?", (r["id"],)))
    planned = {}
    for route in plan["routes"]:
        for st in route["stops"]:
            planned.setdefault(route["vehicle_id"], []).extend(db.q("SELECT * FROM bags WHERE request_id=?", (st["id"],)))
    pl = _partner_loads(mats, picked, planned)
    for route in plan["routes"]:
        vloads = pl.get(route["vehicle_id"])
        if not vloads:
            continue
        if route["stops"]:
            last = route["stops"][-1]
            lp = {"lat": last["lat"], "lng": last["lng"],
                  "t": planner._hm(last["eta"]) + planner.DEFAULT_PARAMS["stop_min"]}
        else:
            lp = {"lat": S.DEPOT["lat"], "lng": S.DEPOT["lng"], "t": planner._hm(C.SHIFT_START)}
        planner.add_dropoff_legs(route, lp, vloads, partners, S.DEPOT, C.SHIFT_END)
        if route.get("note"):
            plan["checks"]["notes"].append(f"รถ {route['vehicle_id']}: {route['note']}")
    plan["date"] = d
    return plan, reqs


def _window_label(r):
    return f"{r['window_start']}–{r['window_end']}"


def _notify_drivers(d, changes, reqs_by_id):
    """changes: [(request_id, vehicle_id)] งานที่เพิ่งได้รถนี้และคนขับยังไม่รับทราบ"""
    by_vehicle = {}
    for rid, vid in changes:
        by_vehicle.setdefault(vid, []).append(rid)
    day = clock.date_label(d)
    if day in ("วันนี้", "พรุ่งนี้"):
        day = f"{day} {clock.date_th(date.fromisoformat(d))}"
    day_txt = day
    for vid, rids in by_vehicle.items():
        users = notify.drivers_of(vid)
        if not users:
            continue
        if len(rids) > NOTIFY_MAX_SEPARATE:
            notify.push(users, "job_new", f"งานใหม่ {len(rids)} จุด · {day_txt}",
                        "แผนเส้นทางเปลี่ยน มีงานใหม่ในรายการของรถคุณ เปิดรายการงานเพื่อรับทราบ",
                        link=f"/driver?date={d}")
            continue
        for rid in sorted(rids):
            r = reqs_by_id[rid]
            u = db.one("SELECT display_name FROM users WHERE id=?", (r["user_id"],)) or {}
            bags = db.one("SELECT COUNT(*) AS n FROM bags WHERE request_id=?", (rid,))["n"]
            notify.push(users, "job_new", f"งานใหม่ #{rid} · {day_txt} เวลา {_window_label(r)}",
                        f"{u.get('display_name') or 'สมาชิก'} · {r.get('address') or '-'} · {bags} ถุง",
                        link=f"/driver/stop/{rid}", request_id=rid)


def replan(reason: str, d=None, notify_drivers: bool = True):
    """จัดเส้นทางของวัน d (ค่าตั้งต้น = วันนี้) คืนแผน หรือ None ถ้าทิ้งผล (reset ระหว่างคิด) / จัดไม่สำเร็จ"""
    d = str(d or clock.today())
    if _closing or sys.is_finalizing():
        return None  # โปรเซสกำลังปิด ไม่เริ่มงานใหม่
    with _locks_guard:
        _arrivals[d] = _arrivals.get(d, 0) + 1
        my = _arrivals[d]
    with _lock_for(d):
        prev = _started.get(d, 0)
        if _started.get(d, 0) >= my:
            # มีรอบคิดที่เริ่มหลังเรามาถึงและจบแล้ว (อ่านข้อมูลล่าสุดแล้ว) ไม่ต้องคิดซ้ำ
            return latest_plan(d)
        with _locks_guard:
            _started[d] = _arrivals[d]
        ver = _version()
        result = None
        try:
            result = _replan_run(reason, d, ver, notify_drivers)
            return result
        finally:
            if result is None:
                _started[d] = prev  # ไม่สำเร็จ/ถูกทิ้ง: ผู้รอคิวต้องคิดเอง


def _replan_run(reason, d, ver, notify_drivers):
    try:
        plan, reqs = _compute(d, quick=str(reason).startswith("คำขอใหม่") or reason in ("picked", "dropoff_received"))
    except RuntimeError as e:
        if _closing or sys.is_finalizing() or "shutdown" in str(e):
            log.info("ข้ามการจัดเส้นทาง %s: โปรเซสกำลังปิด", d)
            return None
        log.exception("จัดเส้นทางล้มเหลว วันที่ %s (%s)", d, reason)
        return None
    except Exception:
        log.exception("จัดเส้นทางล้มเหลว วันที่ %s (%s)", d, reason)
        return None
    reqs_by_id = {r["id"]: r for r in reqs}
    with db.LOCK:
        if _version() != ver:
            log.info("ทิ้งผลจัดเส้นทาง %s: มี reset ระหว่างคิด", d)
            return None
        changes = []
        with db.tx() as c:
            c.execute("INSERT INTO plans(created_at,date,reason,plan) VALUES(?,?,?,?)",
                      (clock.now().isoformat(timespec="seconds"), d, reason, json.dumps(plan, ensure_ascii=False)))
            placed = set()
            for route in plan["routes"]:
                for st in route["stops"]:
                    placed.add(st["id"])
                    r = reqs_by_id[st["id"]]
                    c.execute("UPDATE requests SET vehicle_id=?, seq=?, eta_min=? WHERE id=? AND status IN ('pending','confirmed')",
                              (route["vehicle_id"], st["seq"], planner._hm(st["eta"]), st["id"]))
                    if r.get("vehicle_id") != route["vehicle_id"] and r.get("driver_ack_vehicle") != route["vehicle_id"]:
                        changes.append((st["id"], route["vehicle_id"]))
            for rid in reqs_by_id:
                if rid not in placed:
                    c.execute("UPDATE requests SET vehicle_id=NULL, seq=NULL, eta_min=NULL WHERE id=? AND status IN ('pending','confirmed')", (rid,))
        events.publish("plan_updated", {"date": d})
        if notify_drivers and changes:
            _notify_drivers(d, changes, reqs_by_id)
    return plan


def replan_all(reason: str = "vehicle_changed", notify_drivers: bool = True):
    """จัดใหม่ทั้งวันนี้และวันล่วงหน้าที่มีคำขอ (คืนแผนของวันนี้)"""
    t = clock.today()
    days = {str(t)}
    for r in db.q("SELECT DISTINCT date FROM requests WHERE date>? AND status IN ('pending','confirmed') ORDER BY date", (str(t),)):
        days.add(r["date"])
    out = None
    for d in sorted(days):
        p = replan(reason, d, notify_drivers)
        if d == str(t):
            out = p
    return out
