import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.ai.command import parse_rules
from app.services.dashboard import build

fails = 0
def ok(c, m):
    global fails
    print(("ผ่าน " if c else "ไม่ผ่าน ") + m)
    fails += 0 if c else 1

V = [1, 2, 3]
r = parse_rules("คนขับรถคันที่สองลาป่วย", V); ok(r["action"] == "deactivate_vehicle" and r["vehicle_id"] == 2, "คันที่สองลาป่วย")
r = parse_rules("รถคัน 2 กลับมาแล้ว", V); ok(r["action"] == "activate_vehicle" and r["vehicle_id"] == 2, "คัน 2 กลับมา")
r = parse_rules("จัดเส้นทางใหม่", V); ok(r["action"] == "replan" and r["vehicle_id"] is None, "จัดเส้นทางใหม่")
r = parse_rules("รถกระบะ 1 เสีย", V); ok(r["action"] == "deactivate_vehicle" and r["vehicle_id"] == 1, "กระบะ 1 เสีย")
r = parse_rules("วันนี้ฝนตก", V); ok(r["action"] == "replan", "ฝนตก")
r = parse_rules("สวัสดี", V); ok(r["action"] == "unknown", "ไม่เข้าใจ")

plan = {"date": "2026-11-30", "baseline_km": 40, "saved_pct": 25, "checks": {"ok": True, "problems": [], "notes": []},
        "dropped": [], "routes": [
    {"vehicle_id": 1, "name": "รถ 1", "color": "#f00", "km": 20.5, "stops": [
        {"id": 10, "seq": 1, "eta": "09:10", "lat": 13.8, "lng": 100.5}, {"id": 11, "seq": 2, "eta": "09:30", "lat": 13.81, "lng": 100.52}],
     "dropoffs": [{"partner_id": 5, "name": "โรงงาน", "lat": 13.7, "lng": 100.4, "eta": "10:00", "kg": 12.5, "materials": ["PET"]}]},
    {"vehicle_id": 2, "name": "รถ 2", "color": "#00f", "km": 9.5, "stops": [], "dropoffs": []}]}
reqs = [{"id": 11, "date": "2026-11-30", "window_start": "09:00", "window_end": "11:00", "member_name": "ก", "bags": 2, "est_kg": 5,
         "status": "confirmed", "flags": '["mixed"]', "lat": 1, "lng": 2},
        {"id": 10, "window_start": "09:00", "window_end": "11:00", "member_name": "ข", "bags": 1, "est_kg": 3, "status": "pending", "flags": []}]
vs = [{"id": 1, "name": "รถ 1", "active": 1}, {"id": 2, "name": "รถ 2", "active": 0}]
b = build(plan, reqs, vs, "2026-11-30")
s = b["summary"]
ok(s["stops"] == 2 and s["vehicles_used"] == 1 and s["vehicles_active"] == 1 and s["km"] == 30.0 and s["saved_pct"] == 25, "ตัวเลขสรุป")
ok([l["dashed"] for l in b["lines"]] == [False, True], "เส้นรับทึบ เส้นส่งประ")
ok(b["factory_pins"][0]["eta"] == "10:00" and b["factory_pins"][0]["kg"] == 12.5, "หมุดโรงงาน")
ok([x["id"] for x in b["requests"]] == [10, 11] and b["requests"][1]["vehicle_id"] == 1 and "lat" not in b["requests"][0], "ตารางคำขอ ไม่มีพิกัด")
ok(b["review"] == [{"request_id": 11, "member": "ก", "flags": ["mixed"]}], "รายการต้องตรวจ")
ok(build(None, [], [], "2026-11-30")["summary"]["stops"] == 0, "แผนว่าง")
sys.exit(1 if fails else 0)
