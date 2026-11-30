import sys, random
sys.path.insert(0, ".")
import importlib.util
spec = importlib.util.spec_from_file_location("pr", "app/services/pickup_request.py")
pr = importlib.util.module_from_spec(spec); spec.loader.exec_module(pr)

fails = 0
def ok(c, msg):
    global fails
    print(("ผ่าน " if c else "ไม่ผ่าน ") + msg)
    if not c: fails += 1

# ค่าสมมติสำหรับทดสอบเท่านั้น
MAT = {"PET": {"price_per_kg": 10.0, "kg_per_piece": 0.5, "accepted": 1},
       "ALU": {"price_per_kg": 3.0, "kg_per_piece": 0.1, "accepted": 1},
       "REJECT": {"price_per_kg": 0.0, "kg_per_piece": 0.2, "accepted": 0}}
SU = {"S": 1, "M": 2, "L": 4}

ok(pr.bag_units("L", SU) == 4, "units ถุง L")
try: pr.bag_units("X", SU); ok(False, "ขนาดผิดต้อง error")
except ValueError: ok(True, "ขนาดผิดต้อง error")
bags = [{"size": "S", "items": [{"material": "PET", "count": 4}]},
        {"size": "M", "items": [{"material": "ALU", "count": 10}, {"material": "REJECT", "count": 5}]}]
ok(pr.request_units(bags, SU) == 3, "units รวม")
ok(pr.bag_est_kg(bags[0]["items"], MAT) == 2.0, "est_kg ถุง A")
ok(pr.bag_est_kg(bags[1]["items"], MAT) == 2.0, "est_kg ถุง B")
ok(pr.bag_est_value(bags[0]["items"], MAT) == 20.0, "est_value ถุง A")
ok(pr.bag_est_value(bags[1]["items"], MAT) == 3.0, "est_value ไม่นับวัสดุที่ไม่รับ")
t = pr.request_totals(bags, MAT, SU)
ok(t == {"units": 3, "est_kg": 4.0, "est_value": 23.0}, f"totals {t}")
ok(pr.bag_est_kg([{"material": "PET", "count": -3}, {"material": "ZZZ", "count": 3}], MAT) == 0, "ชิ้นติดลบ/วัสดุไม่รู้จัก = 0")
ok(pr.money(0.125) == 0.13 and pr.money(2.004) == 2.0, "ปัดครึ่งขึ้น")

crit = {"min_kg": 1.0, "mixed_policy": "flag"}
ok(pr.request_flags(bags, 4.0, crit) == [], "ไม่มีธง")
ok("below_min" in pr.request_flags(bags, 0.5, crit), "below_min")
ok("mixed" in pr.request_flags([{"mixed": True}], 4.0, crit), "mixed (flag)")
ok("mixed" not in pr.request_flags([{"mixed": True}], 4.0, {"min_kg": 1, "mixed_policy": "accept"}), "mixed (accept) ไม่ติดธง")
ok("bag_rejected" in pr.request_flags([{"accepted": False}], 4.0, crit), "bag_rejected")
ok("mock_ai" in pr.request_flags(bags, 4.0, crit, "mock"), "mock_ai")
ok("mock_ai" not in pr.request_flags(bags, 4.0, crit, "ollama"), "ai จริงไม่ติด mock_ai")

for _ in range(500):
    c = pr.new_code6()
    if len(c) != 6 or any(ch in "0O1I" for ch in c) or any(ch not in pr.CODE_ALPHABET for ch in c):
        ok(False, f"code6 ผิด {c}"); break
else: ok(True, "code6 500 ครั้ง ยาว 6 ไม่มี 0 O 1 I")
ok(pr.new_code6(random.Random(1)) == pr.new_code6(random.Random(1)), "code6 รับ rng ได้")

ok([pr.bag_letter(i) for i in (0, 1, 25, 26, 27)] == ["A", "B", "Z", "AA", "AB"], "ป้าย A B ... AA")
ok(pr.bag_label(12, 2) == "12-C", "ป้ายถุง 12-C")
ok(pr.qr_text(12, "ABC234") == "YK1:12:ABC234", "ข้อความ QR")
ok(pr.parse_qr("YK1:12:abc234") == {"id": 12, "code": "ABC234"}, "parse QR")
ok(pr.parse_qr("YKD1:3:ABC234") is None and pr.parse_qr("YK1:x:ABC234") is None and pr.parse_qr("") is None, "parse QR ผิดรูปแบบ")

ok(pr.is_past_window("2026-11-30", "11:00", "2026-11-30", "11:30") is True, "ช่วงวันนี้ผ่านแล้ว")
ok(pr.is_past_window("2026-11-30", "13:00", "2026-11-30", "11:30") is False, "ช่วงวันนี้ยังไม่ผ่าน")
ok(pr.is_past_window("2026-12-01", "09:00", "2026-11-30", "23:00") is False, "พรุ่งนี้ไม่ผ่าน")
ok(pr.is_past_window("2026-11-29", "17:00", "2026-11-30", "00:10") is True, "เมื่อวานผ่านแล้ว")
sys.exit(1 if fails else 0)
