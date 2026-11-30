# W1 · B-drop — สูตรของบนรถและยอดเงิน

เครื่อง B เลน B-drop รอบ W1
อ่าน steering ทั้งหมด และ docs/starter-prompt.md ข้อ 11 ก่อน รอบนี้ยังไม่มีโครงระบบ สร้างเฉพาะฟังก์ชันบริสุทธิ์:
1. app/services/loads.py (ไม่แตะฐานข้อมูล):
   money(x) ปัดครึ่งขึ้น 2 ตำแหน่ง math.floor(x*100+0.5)/100 · split_actual_kg(bags, materials) แบ่งน้ำหนักจริงของถุงตามสัดส่วนน้ำหนักประมาณของวัสดุ
   loads_by_destination(bags, materials) ของบนรถแยกตามปลายทาง (materials.factory) · dropoff_amount(items, prices) = น้ำหนักที่ชั่ง × ราคาคู่ค้าล่าสุด รายวัสดุ
   dropoff_flags(load_kg, weighed_kg, prices, pay_method, confirm_dist_m) -> weight_diff (ต่างเกิน 5%), no_price, credit, scan_far
   finance_summary(dropoffs, member_values) -> รับแล้ว / มูลค่าจ่ายสมาชิกของของชุดเดียวกัน / ส่วนต่าง / ยังอยู่บนรถ
   รอบ W2 จะเขียน dropoff.py ที่ใช้ฟังก์ชันเหล่านี้
2. tests/b_loads_check.py ตรวจทุกฟังก์ชัน รวมกรณีปัดเศษ (2.675 → 2.68), ไม่มีราคา, น้ำหนักต่าง 5.1%
   รัน: docker run --rm -v "${PWD}:/w" -w /w python:3.12-slim python tests/b_loads_check.py
ห้ามสร้างหรือแก้ไฟล์อื่น จบแล้วรายงานผลการรันตามจริง ทำรายการ /check (ข้ามข้อ docker compose)
