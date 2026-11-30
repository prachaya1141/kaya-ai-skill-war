import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services import loads as L  # noqa: E402

fails = 0


def ok(c, msg):
    global fails
    print(("ผ่าน  " if c else "ไม่ผ่าน  ") + msg)
    if not c:
        fails += 1


MAT = {
    "PET": {"kg_per_piece": 0.03, "factory": 1},
    "ALU": {"kg_per_piece": 0.015, "factory": 2},
    "PAPER": {"kg_per_piece": 0.1, "factory": 2},
    "REJECT": {"kg_per_piece": 0.0, "factory": None},
}

# money
ok(L.money(2.675) == 2.68, "money 2.675 -> 2.68")
ok(L.money(1.005) in (1.0, 1.01), "money 1.005 ไม่ล้ม")
ok(L.money(0) == 0, "money 0")
ok(L.money(10) == 10.0, "money จำนวนเต็ม")

# split_actual_kg
bags = [
    {"items": [{"material": "PET", "count": 10}, {"material": "ALU", "count": 20}], "actual_kg": 1.0, "found": 1},
    {"items": json.dumps([{"material": "PET", "count": 5}]), "actual_kg": 0.2, "found": 1},
    {"items": [{"material": "PAPER", "count": 3}], "actual_kg": 9, "found": 0},   # ไม่พบ ข้าม
    {"items": [{"material": "PAPER", "count": 3}], "actual_kg": None},           # ยังไม่ชั่ง ข้าม
]
s = L.split_actual_kg(bags, MAT)
ok(abs(s["PET"] - 0.7) < 1e-6 and abs(s["ALU"] - 0.5) < 1e-6, "แบ่งตามสัดส่วน 0.3:0.3 และ JSON string: %s" % s)
ok("PAPER" not in s, "ข้ามถุงไม่พบ/ไม่ชั่ง")
three = [{"items": [{"material": "PET", "count": 1}, {"material": "ALU", "count": 1}, {"material": "PAPER", "count": 1}],
          "actual_kg": 1.0}]
ok(abs(sum(L.split_actual_kg(three, MAT).values()) - 1.0) < 1e-9, "ผลรวมตรงน้ำหนักจริง")
zero = [{"items": [{"material": "REJECT", "count": 2}], "actual_kg": 0.5}]
ok(L.split_actual_kg(zero, MAT) == {"REJECT": 0.5}, "ประมาณเป็นศูนย์ ใช้วัสดุเดียวทั้งก้อน")

# loads_by_destination
d = L.loads_by_destination(bags + zero, MAT)
ok(d == {1: {"PET": 0.7}, 2: {"ALU": 0.5}}, "แยกตามปลายทาง ตัดวัสดุไม่มีปลายทาง: %s" % d)

# dropoff_amount
r = L.dropoff_amount([{"material": "PET", "weighed_kg": 10}, {"material": "ALU", "weighed_kg": 0.5}],
                     {"PET": 9.5, "ALU": 40})
ok(r["amount"] == 115.0, "ยอด 95+20 = 115")
r = L.dropoff_amount([{"material": "PET", "weighed_kg": 1}], {"PET": 2.675})
ok(r["amount"] == 2.68, "ยอดปัดเศษ 2.675 -> 2.68")
r = L.dropoff_amount([{"material": "PET", "weighed_kg": 1}, {"material": "GLASS", "weighed_kg": 3}], {"PET": 5})
ok(r["amount"] == 5.0 and r["items"][1]["price_per_kg"] is None and r["items"][1]["amount"] == 0.0, "ไม่มีราคา: ยอดแถว 0")

# dropoff_flags
P = {"PET": 9.5}
ok(L.dropoff_flags(100, 100, P, "cash", 20) == [], "ปกติไม่มีธง")
ok(L.dropoff_flags(100, 105, P, "cash", 20) == [], "ต่าง 5.0% ไม่ติดธง")
ok("weight_diff" in L.dropoff_flags(100, 105.1, P, "cash", 20), "ต่าง 5.1% ติด weight_diff")
ok("weight_diff" in L.dropoff_flags(100, 94.9, P, "cash", 20), "ต่ำกว่า 5.1% ติด weight_diff")
ok("credit" in L.dropoff_flags(100, 100, P, "credit", 20), "วางบิลติด credit")
ok("scan_far" in L.dropoff_flags(100, 100, P, "cash", 500), "สแกนไกล")
ok("scan_far" not in L.dropoff_flags(100, 100, P, "cash", None), "ไม่มีระยะ ไม่ติด")
ok("no_price" in L.dropoff_flags({"GLASS": 5}, {"GLASS": 5}, {}, "cash", 10), "ไม่มีราคา (dict)")
ok("no_price" not in L.dropoff_flags({"PET": 5}, {"PET": 5}, P, "cash", 10), "มีราคา (dict)")
ok("no_price" in L.dropoff_flags(100, 100, {}, "cash", 10), "ไม่มีราคา (ตัวเลขรวม)")
ok(L.dropoff_flags(0, 0, P, "cash", 0) == [], "ศูนย์ ไม่หารศูนย์")

# finance_summary
ds = [
    {"status": "received", "amount": 115.0, "load_kg": 12, "request_ids": [1, 2]},
    {"status": "received", "amount": 50.0, "load_kg": 5, "request_ids": [2, 3]},
    {"status": "arrived", "amount": None, "load_kg": 7.5, "request_ids": [4]},
    {"status": "open", "load_kg": 2, "request_ids": [5]},
    {"status": "cancelled", "load_kg": 99, "request_ids": [6]},
]
f = L.finance_summary(ds, {1: 60, 2: 40, 3: 20.555, 4: 999})
ok(f["received"] == 165.0, "รับแล้ว 165")
ok(f["member_value"] == 120.56, "มูลค่าสมาชิก นับคำขอ 2 ครั้งเดียว: %s" % f["member_value"])
ok(f["margin"] == 44.44, "ส่วนต่าง: %s" % f["margin"])
ok(f["on_vehicle_kg"] == 9.5, "ยังอยู่บนรถ 9.5 (ไม่นับ cancelled)")
f0 = L.finance_summary([], {})
ok(f0["received"] == 0 and f0["margin"] == 0 and f0["on_vehicle_kg"] == 0, "ว่างเปล่า")

print("ไม่ผ่าน %d ข้อ" % fails if fails else "ผ่านทั้งหมด")
sys.exit(1 if fails else 0)
