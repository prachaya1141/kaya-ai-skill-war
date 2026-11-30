"""ตัวแก้โจทย์เส้นทาง (OR-Tools CVRPTW) ฟังก์ชันบริสุทธิ์ ไม่แตะฐานข้อมูล

stops    : [{id, lat, lng, units, est_kg, window_id, locked_vehicle?}]
vehicles : [{id, name, color, capacity_units}]   (เฉพาะรถที่เปิดใช้งาน)
depot    : {lat, lng}
windows  : [{id, start "HH:MM", end "HH:MM"}]
params   : {detour: 1.35, speed_kmh: 22, stop_min: 6, drop_min: 15}  (ค่าตัวอย่างตามข้อ 5 และ 12)
เวลาในตัวคำนวณเป็นนาทีนับจากเที่ยงคืน แสดงผลเป็น "HH:MM"
"""
import itertools
import math
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

DEFAULT_PARAMS = {"detour": 1.35, "speed_kmh": 22.0, "stop_min": 6, "drop_min": 15}
DROP_PENALTY_M = 10_000_000  # ค่าปรับการทิ้งจุด (เมตรเทียบเท่า) สูงกว่าระยะใดๆ ในย่านนี้
MAX_WAIT_MIN = 600
MAX_DROPOFF_PERMUTE = 6


# ---------- ตัวช่วย ----------
def _p(params):
    return {**DEFAULT_PARAMS, **(params or {})}


def _hm(s):
    h, m = str(s).split(":")[:2]
    return int(h) * 60 + int(m)


def _fmt(minutes):
    m = int(round(minutes))
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def _km(a, b, detour):
    """เส้นตรง haversine × detour (กม.)"""
    r = 6371.0088
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp = p2 - p1
    dl = math.radians(b["lng"] - a["lng"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h)) * detour


def _travel_min(km, speed):
    return int(math.ceil(km / speed * 60 - 1e-9))


def _win_bounds(stop, wmap, shift_s, shift_e):
    w = wmap.get(stop.get("window_id"))
    if not w:
        return shift_s, shift_e
    return _hm(w["start"]), _hm(w["end"])


def _round1(x):
    return round(x + 1e-12, 1)


# ---------- ตัวแก้โจทย์ ----------
def solve(stops, vehicles, depot, windows, shift_start, shift_end, params=None, time_limit_s=3):
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2

    pr = _p(params)
    detour, speed, svc = pr["detour"], pr["speed_kmh"], pr["stop_min"]
    shift_s, shift_e = _hm(shift_start), _hm(shift_end)
    wmap = {w["id"]: w for w in windows}
    stops = list(stops)
    vehicles = list(vehicles)
    n, nv = len(stops), len(vehicles)

    assigned = {v["id"]: [] for v in vehicles}  # vehicle_id -> [stop index]
    dropped = []

    if n and nv:
        pts = [depot] + stops
        dist = [[int(round(_km(a, b, detour) * 1000)) for b in pts] for a in pts]
        tmin = [[_travel_min(dist[i][j] / 1000.0, speed) for j in range(n + 1)] for i in range(n + 1)]

        mgr = pywrapcp.RoutingIndexManager(n + 1, nv, 0)
        routing = pywrapcp.RoutingModel(mgr)

        def d_cb(i, j):
            return dist[mgr.IndexToNode(i)][mgr.IndexToNode(j)]

        cost = routing.RegisterTransitCallback(d_cb)
        routing.SetArcCostEvaluatorOfAllVehicles(cost)

        def load_cb(i):
            node = mgr.IndexToNode(i)
            return int(stops[node - 1]["units"]) if node else 0

        lcb = routing.RegisterUnaryTransitCallback(load_cb)
        routing.AddDimensionWithVehicleCapacity(
            lcb, 0, [int(v["capacity_units"]) for v in vehicles], True, "load")

        def t_cb(i, j):
            a, b = mgr.IndexToNode(i), mgr.IndexToNode(j)
            return tmin[a][b] + (svc if a else 0)

        tcb = routing.RegisterTransitCallback(t_cb)
        routing.AddDimension(tcb, MAX_WAIT_MIN, 1440, False, "time")
        tdim = routing.GetDimensionOrDie("time")

        for k in range(n):
            lo, hi = _win_bounds(stops[k], wmap, shift_s, shift_e)
            idx = mgr.NodeToIndex(k + 1)
            tdim.CumulVar(idx).SetRange(lo, hi)
            routing.AddDisjunction([idx], DROP_PENALTY_M)
            lv = stops[k].get("locked_vehicle")
            if lv is not None:
                vi = next((i for i, v in enumerate(vehicles) if v["id"] == lv), None)
                if vi is not None:
                    routing.VehicleVar(idx).SetValues([-1, vi])
        for vi in range(nv):
            tdim.CumulVar(routing.Start(vi)).SetRange(shift_s, shift_s)
            tdim.CumulVar(routing.End(vi)).SetRange(shift_s, shift_e)

        sp = pywrapcp.DefaultRoutingSearchParameters()
        sp.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        sp.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        sp.time_limit.FromMilliseconds(int(time_limit_s * 1000))
        sol = routing.SolveWithParameters(sp)

        if sol:
            for vi, v in enumerate(vehicles):
                idx = routing.Start(vi)
                while not routing.IsEnd(idx):
                    node = mgr.IndexToNode(idx)
                    if node:
                        assigned[v["id"]].append(node - 1)
                    idx = sol.Value(routing.NextVar(idx))
            done = {k for ks in assigned.values() for k in ks}
        else:
            done = set()
        for k in range(n):
            if k not in done:
                dropped.append({"id": stops[k]["id"], "reason": "ความจุรถหรือช่วงนัดไม่พอ ลองเลื่อนวันหรือเปิดรถเพิ่ม"})
    else:
        why = "ไม่มีรถที่เปิดใช้งาน เปิดรถอย่างน้อย 1 คัน" if not nv else ""
        for s in stops:
            dropped.append({"id": s["id"], "reason": why})

    routes, base_total = [], 0.0
    for v in vehicles:
        routes.append(_build_route(v, [stops[k] for k in assigned[v["id"]]], depot, wmap, shift_s, pr))
        order = sorted(assigned[v["id"]])  # ลำดับที่แจ้ง = ลำดับในรายการนำเข้า
        base_total += _loop_km([depot] + [stops[k] for k in order] + [depot], detour)

    total = sum(r["km"] for r in routes)
    plan = {
        "date": None,
        "routes": routes,
        "dropped": dropped,
        "baseline_km": _round1(base_total),
        "saved_pct": _round1((base_total - total) / base_total * 100) if base_total > 0 else 0.0,
    }
    plan["checks"] = check_plan(plan, stops, vehicles, depot, windows, shift_start, shift_end, params)
    return plan


def _loop_km(points, detour):
    return sum(_km(a, b, detour) for a, b in zip(points, points[1:]))


def _build_route(v, rstops, depot, wmap, shift_s, pr):
    """คำนวณ ETA จากลำดับจริง (km_pickup = ศูนย์ → จุดรับสุดท้าย, km_dropoff = จุดสุดท้าย → ศูนย์ ยังไม่มีส่งของ)"""
    detour, speed, svc = pr["detour"], pr["speed_kmh"], pr["stop_min"]
    t, prev, km_pick, out = shift_s, depot, 0.0, []
    for i, s in enumerate(rstops, 1):
        d = _km(prev, s, detour)
        km_pick += d
        t = t + _travel_min(d, speed)
        lo = _hm(wmap[s["window_id"]]["start"]) if s.get("window_id") in wmap else 0
        t = max(t, lo)
        out.append({"id": s["id"], "seq": i, "eta": _fmt(t), "window_id": s.get("window_id"),
                    "lat": s["lat"], "lng": s["lng"], "units": s["units"], "est_kg": s.get("est_kg", 0)})
        t += svc
        prev = s
    back = _km(prev, depot, detour)
    t_end = t + (_travel_min(back, speed) if rstops else 0)
    return {
        "vehicle_id": v["id"], "name": v.get("name"), "color": v.get("color"), "stops": out,
        "km_pickup": _round1(km_pick), "km_dropoff": _round1(back if rstops else 0.0),
        "km": _round1(km_pick + (back if rstops else 0.0)),
        "start": _fmt(shift_s), "end": _fmt(t_end if rstops else shift_s), "dropoffs": [],
    }


# ---------- ตรวจคำตอบซ้ำแบบอิสระ ----------
def check_plan(plan, stops, vehicles, depot, windows, shift_start, shift_end, params=None):
    """คำนวณเวลาใหม่จากลำดับจุดในแผนเอง ไม่ใช้เวลาที่ตัวแก้โจทย์รายงาน"""
    pr = _p(params)
    shift_s, shift_e = _hm(shift_start), _hm(shift_end)
    wmap = {w["id"]: w for w in windows}
    byid = {s["id"]: s for s in stops}
    cap = {v["id"]: int(v["capacity_units"]) for v in vehicles}
    problems, notes, seen = [], [], []
    for r in plan["routes"]:
        load, t, prev = 0, shift_s, depot
        for st in r["stops"]:
            s = byid.get(st["id"])
            if s is None:
                problems.append(f"จุด {st['id']} ไม่อยู่ในรายการคำขอ")
                continue
            seen.append(st["id"])
            load += int(s["units"])
            t += _travel_min(_km(prev, s, pr["detour"]), pr["speed_kmh"])
            lo, hi = _win_bounds(s, wmap, shift_s, shift_e)
            t = max(t, lo)
            if t > hi:
                problems.append(f"คำขอ {s['id']} ถึง {_fmt(t)} เกินช่วงนัด {_fmt(lo)}–{_fmt(hi)}")
            lv = s.get("locked_vehicle")
            if lv is not None and lv in cap and lv != r["vehicle_id"]:
                problems.append(f"คำขอ {s['id']} ต้องอยู่รถคันเดิม")
            t += pr["stop_min"]
            prev = s
        if load > cap.get(r["vehicle_id"], 0):
            problems.append(f"รถ {r['vehicle_id']} บรรทุก {load} หน่วย เกินความจุ {cap.get(r['vehicle_id'], 0)}")
        if r["stops"]:
            end = t + _travel_min(_km(prev, depot, pr["detour"]), pr["speed_kmh"])
            if end > shift_e and not r.get("dropoffs"):
                problems.append(f"รถ {r['vehicle_id']} กลับศูนย์ {_fmt(end)} หลังเลิกกะ")
    seen += [d["id"] for d in plan["dropped"]]
    if sorted(seen, key=str) != sorted((s["id"] for s in stops), key=str):
        problems.append("จุดที่จัดไม่ครบหรือซ้ำ")
    if plan["dropped"]:
        notes.append(f"จัดไม่ลง {len(plan['dropped'])} จุด")
    return {"ok": not problems, "problems": problems, "notes": notes}


# ---------- ช่วงส่งของต่อท้าย ----------
def add_dropoff_legs(route, last_point, partner_loads, partners, depot, shift_end="18:00", params=None):
    """จุดรับสุดท้าย → ปลายทาง (ลองทุกลำดับ ไม่เกิน 6 แห่ง เลือกสั้นสุด) → ศูนย์

    last_point    : {lat, lng, t} t = นาทีที่ออกจากจุดรับสุดท้าย (นับจากเที่ยงคืน) หรือ "HH:MM"
    partner_loads : {partner_id: {kg, materials}}  (kg จากโค้ดคำนวณ ไม่ใช่ AI)
    partners      : {id: {name, lat, lng}} หรือรายการที่มี id
    แก้ route ตรงนั้นและคืน route
    """
    pr = _p(params)
    detour, speed, drop_min = pr["detour"], pr["speed_kmh"], pr["drop_min"]
    if not isinstance(partners, dict):
        partners = {p["id"]: p for p in partners}
    t0 = last_point["t"]
    t0 = _hm(t0) if isinstance(t0, str) else t0
    ids = [pid for pid in partner_loads if pid in partners]
    # ปลายทางเกิน 6 แห่ง: เลือก 6 แห่งที่ของมากสุดเข้ารอบเรียงลำดับ ที่เหลือต่อท้ายด้วยแห่งที่ใกล้สุดก่อน
    head = sorted(ids, key=lambda i: -float(partner_loads[i].get("kg", 0)))[:MAX_DROPOFF_PERMUTE]
    tail = [i for i in ids if i not in head]

    def chain_km(order):
        pts = [last_point] + [partners[i] for i in order] + [depot]
        return _loop_km(pts, detour)

    best = min(itertools.permutations(head), key=chain_km) if head else ()
    order = list(best)
    cur = partners[order[-1]] if order else last_point
    while tail:
        nxt = min(tail, key=lambda i: _km(cur, partners[i], detour))
        order.append(nxt)
        tail.remove(nxt)
        cur = partners[nxt]

    t, prev, km_drop, drops = t0, last_point, 0.0, []
    for pid in order:
        p = partners[pid]
        d = _km(prev, p, detour)
        km_drop += d
        t += _travel_min(d, speed)
        drops.append({"partner_id": pid, "name": p.get("name"), "lat": p["lat"], "lng": p["lng"],
                      "eta": _fmt(t), "kg": round(float(partner_loads[pid].get("kg", 0)), 2),
                      "materials": list(partner_loads[pid].get("materials", []))})
        t += drop_min
        prev = p
    back = _km(prev, depot, detour)
    km_drop += back
    t += _travel_min(back, speed)

    route["km_dropoff"] = _round1(km_drop)
    route["km"] = _round1(route.get("km_pickup", 0) + km_drop)
    route["end"] = _fmt(t)
    route["dropoffs"] = drops
    if t > _hm(shift_end):
        route["note"] = f"กลับศูนย์ {_fmt(t)} หลังเลิกกะ {shift_end}"
    else:
        route.pop("note", None)
    return route


# ---------- รันในโปรเซสแยก ----------
_pool = None


def solve_in_process(*args, **kwargs):
    """เรียก solve ในโปรเซสแยก (spawn) ไม่แย่ง GIL กับคำขออื่น"""
    global _pool
    if _pool is None:
        _pool = ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))
    try:
        return _pool.submit(solve, *args, **kwargs).result()
    except Exception:
        _pool = None  # โปรเซสพัง สร้างใหม่ครั้งหน้า
        raise
