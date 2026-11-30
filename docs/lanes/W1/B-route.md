# W1 · B-route — ตัวแก้โจทย์เส้นทาง (ไฟล์เดี่ยว)

เครื่อง B เลน B-route รอบ W1
อ่าน steering ทั้งหมด และ docs/starter-prompt.md ข้อ 5 และ 12 ก่อน รอบนี้ยังไม่มีโครงระบบ สร้างเฉพาะไฟล์ที่ไม่พึ่งใคร:
1. app/services/planner.py ฟังก์ชันบริสุทธิ์ (ไม่แตะฐานข้อมูล):
   solve(stops, vehicles, depot, windows, shift_start, shift_end, params, time_limit_s=3) -> plan dict ตามรูปแบบใน contract.md (ยกเว้น dropoffs)
   OR-Tools CVRPTW: PATH_CHEAPEST_ARC + GUIDED_LOCAL_SEARCH, ความจุเป็นหน่วยถุง, ช่วงนัด, จุดที่ลงไม่ได้ทิ้งด้วย disjunction และรายงานใน dropped
   จุดที่ล็อกกับรถคันเดิม (locked_vehicle), ระยะ = เส้นตรง haversine × 1.35, ความเร็ว 22 กม./ชม., จอดจุดละ 6 นาที
   ตัวเทียบ baseline (วิ่งตามลำดับที่แจ้ง) และ checks ตรวจคำตอบซ้ำแบบอิสระ (ถึงในช่วงนัด ไม่เกินความจุ)
   รันในโปรเซสแยกได้ (ProcessPoolExecutor spawn) ผ่าน solve_in_process(...)
2. add_dropoff_legs(route, last_point, partner_loads, partners, depot): จุดรับสุดท้าย → ปลายทาง (ลองทุกลำดับ ไม่เกิน 6 แห่ง เลือกสั้นสุด) → ศูนย์
   จอดส่งของแห่งละ 15 นาที คืน km_pickup, km_dropoff, km, end, dropoffs[] และเพิ่ม note เมื่อกลับหลังเลิกกะ (ไม่ถือว่าแผนไม่ผ่าน)
3. tests/b_planner_check.py: จุดสุ่ม 20 จุดในย่านลาดพร้าว (seed คงที่) ตรวจรถ 2 คันรับครบ, ไม่เกินความจุ, ถึงในช่วงนัด, ช่วงส่งของต่อท้ายถูกต้อง, ปิดรถ 1 คันแล้วรายงาน dropped
   รัน: docker run --rm -v "${PWD}:/w" -w /w python:3.12-slim sh -c "pip install -q ortools==9.11.4210 && python tests/b_planner_check.py"
ห้ามสร้างหรือแก้ไฟล์อื่น จบแล้วรายงานผลการรันตามจริง ทำรายการ /check (ข้ามข้อ docker compose)
