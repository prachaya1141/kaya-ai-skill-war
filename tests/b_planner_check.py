"""ตรวจ planner (ตรรกะบริสุทธิ์) รัน:
docker run --rm -v "${PWD}:/w" -w /w python:3.12-slim sh -c "pip install -q ortools==9.11.4210 && python tests/b_planner_check.py"
"""
import itertools
import random
import sys

sys.path.insert(0, ".")
from app.services import planner as P

fails = 0


def ok(c, msg):
    global fails
    print(("ผ่าน " if c else "ไม่ผ่าน ") + msg)
    if not c:
        fails += 1


def main():

    DEPOT = {"lat": 13.8105, "lng": 100.5545}
    WINDOWS = [{"id": 1, "start": "09:00", "end": "11:00"}, {"id": 2, "start": "11:00", "end": "13:00"},
               {"id": 3, "start": "13:00", "end": "15:00"}, {"id": 4, "start": "15:00", "end": "17:00"}]
    rng = random.Random(42)
    STOPS = [{"id": 100 + i, "lat": 13.79 + rng.random() * 0.04, "lng": 100.55 + rng.random() * 0.05,
              "units": rng.choice([1, 2, 2, 4]), "est_kg": round(rng.random() * 6 + 1, 1),
              "window_id": rng.choice([1, 2, 3, 4])} for i in range(20)]
    VEH = [{"id": 1, "name": "รถ 1", "color": "#2563eb", "capacity_units": 40},
           {"id": 2, "name": "รถ 2", "color": "#16a34a", "capacity_units": 40}]
    total_units = sum(s["units"] for s in STOPS)
    print("หน่วยรวม", total_units)

    # 1) รถ 2 คัน รับครบ
    plan = P.solve(STOPS, VEH, DEPOT, WINDOWS, "08:00", "18:00", None, time_limit_s=2)
    got = [s["id"] for r in plan["routes"] for s in r["stops"]]
    ok(sorted(got) == sorted(s["id"] for s in STOPS) and not plan["dropped"], "รถ 2 คันรับครบ 20 จุด")
    ok(all(sum(s["units"] for s in r["stops"]) <= 40 for r in plan["routes"]), "ไม่เกินความจุ")
    ok(plan["checks"]["ok"], f"ตัวตรวจอิสระผ่าน {plan['checks']['problems']}")
    # ตรวจ ETA เองอีกรอบ
    w = {x["id"]: x for x in WINDOWS}
    inwin = all(w[s["window_id"]]["start"] <= s["eta"] <= w[s["window_id"]]["end"] for r in plan["routes"] for s in r["stops"])
    ok(inwin, "ทุกจุดถึงในช่วงนัด")
    ok(plan["baseline_km"] > 0 and plan["saved_pct"] > 0, f"สั้นกว่าวิ่งตามลำดับแจ้ง {plan['saved_pct']}% (baseline {plan['baseline_km']} กม.)")
    ok(all(r["km"] == round(r["km_pickup"] + r["km_dropoff"], 1) or abs(r["km"] - r["km_pickup"] - r["km_dropoff"]) < 0.11 for r in plan["routes"]), "km = pickup + dropoff")

    # 2) จุดล็อกรถ
    locked = [dict(s) for s in STOPS]
    locked[0]["locked_vehicle"] = 2
    locked[1]["locked_vehicle"] = 1
    p2 = P.solve(locked, VEH, DEPOT, WINDOWS, "08:00", "18:00", None, time_limit_s=1)
    where = {s["id"]: r["vehicle_id"] for r in p2["routes"] for s in r["stops"]}
    ok(where.get(locked[0]["id"]) == 2 and where.get(locked[1]["id"]) == 1, "จุดล็อกอยู่รถคันเดิม")

    # 3) ปิดรถ 1 คัน: เหลือรถเดียว ต้องมี dropped และไม่ล้ม
    p3 = P.solve(STOPS, VEH[:1], DEPOT, WINDOWS, "08:00", "18:00", None, time_limit_s=2)
    placed = [s["id"] for r in p3["routes"] for s in r["stops"]]
    ok(total_units > 40 and len(p3["dropped"]) > 0, f"ปิดรถ 1 คัน จัดไม่ลง {len(p3['dropped'])} จุด")
    ok(sum(s["units"] for s in p3["routes"][0]["stops"]) <= 40, "รถคันเดียวไม่เกินความจุ")
    ok(len(placed) + len(p3["dropped"]) == 20 and not set(placed) & {d["id"] for d in p3["dropped"]}, "รับ + ทิ้ง = 20 ไม่ซ้ำ")
    ok(all(d["reason"] for d in p3["dropped"]), "dropped มีเหตุผล")
    ok(p3["checks"]["ok"], "แผนที่ทิ้งบางจุดยังผ่านตัวตรวจ")
    p0 = P.solve(STOPS, [], DEPOT, WINDOWS, "08:00", "18:00", None)
    ok(len(p0["dropped"]) == 20 and p0["routes"] == [], "ไม่มีรถเลย: ทิ้งทั้งหมดไม่ล้ม")

    # 4) ช่วงส่งของ
    route = plan["routes"][0]
    last = route["stops"][-1]
    t_last = int(last["eta"][:2]) * 60 + int(last["eta"][3:]) + 6
    partners = {10: {"name": "โรงงาน ก", "lat": 13.70, "lng": 100.45}, 11: {"name": "ร้าน ข", "lat": 13.95, "lng": 100.62},
                12: {"name": "โรงงาน ค", "lat": 13.78, "lng": 100.70}}
    loads = {10: {"kg": 30.5, "materials": ["PET"]}, 11: {"kg": 12, "materials": ["ALU"]}, 12: {"kg": 8.25, "materials": ["GLASS"]}}
    lp = {"lat": last["lat"], "lng": last["lng"], "t": t_last}
    pick_before = route["km_pickup"]
    P.add_dropoff_legs(route, lp, loads, partners, DEPOT)
    best = min(P._loop_km([lp] + [partners[i] for i in o] + [DEPOT], 1.35) for o in itertools.permutations(loads))
    ok(abs(route["km_dropoff"] - round(best, 1)) < 0.06, f"ลำดับปลายทางสั้นสุด ({route['km_dropoff']} กม.)")
    ok(route["km_pickup"] == pick_before and abs(route["km"] - (pick_before + route["km_dropoff"])) < 0.06, "km รวมถูก")
    ok(len(route["dropoffs"]) == 3 and {d["partner_id"] for d in route["dropoffs"]} == {10, 11, 12}, "dropoffs ครบ 3 แห่ง")
    etas = [d["eta"] for d in route["dropoffs"]]
    ok(etas == sorted(etas), "ETA ปลายทางเรียงตามเวลา")
    # เวลาแต่ละช่วง: จอด 15 นาทีต่อแห่ง
    d0, d1 = route["dropoffs"][0], route["dropoffs"][1]
    gap = (int(d1["eta"][:2]) * 60 + int(d1["eta"][3:])) - (int(d0["eta"][:2]) * 60 + int(d0["eta"][3:]))
    leg = P._travel_min(P._km(d0, d1, 1.35), 22)
    ok(gap == 15 + leg, f"จอดส่งของ 15 นาที (ห่าง {gap} = 15 + {leg})")
    ok(route["dropoffs"][0]["kg"] in (30.5, 12.0, 8.25), "kg ตามที่ส่งเข้ามา")
    # เลิกกะ -> มี note ไม่ล้ม
    late = {"lat": last["lat"], "lng": last["lng"], "t": 17 * 60 + 30}
    r2 = P.add_dropoff_legs(dict(route), late, loads, partners, DEPOT)
    ok("note" in r2 and "หลังเลิกกะ" in r2["note"], "กลับหลังเลิกกะ มี note")
    r3 = P.add_dropoff_legs(dict(route), lp, {}, partners, DEPOT)
    ok(r3["dropoffs"] == [] and "note" not in r3, "ไม่มีของส่ง: กลับศูนย์ตรงๆ")

    # 5) โปรเซสแยก
    if True:
        p5 = P.solve_in_process(STOPS[:6], VEH, DEPOT, WINDOWS, "08:00", "18:00", None, 1)
        ok(len([s for r in p5["routes"] for s in r["stops"]]) == 6, "solve_in_process (spawn) ใช้งานได้")

    print("\nผลรวม:", "ผ่านทั้งหมด" if not fails else f"ไม่ผ่าน {fails} ข้อ")
    sys.exit(1 if fails else 0)



if __name__ == "__main__":
    main()
