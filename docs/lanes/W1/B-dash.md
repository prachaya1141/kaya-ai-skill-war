# W1 · B-dash — ตัวแปลงคำสั่งแบบกฎ + ตัวประกอบข้อมูลแดชบอร์ด

เครื่อง B เลน B-dash รอบ W1
อ่าน steering ทั้งหมด และ docs/starter-prompt.md ข้อ 4 และ 7 (ส่วนแดชบอร์ดจัดรถ) ก่อน รอบนี้ยังไม่มีโครงระบบ สร้างเฉพาะฟังก์ชันบริสุทธิ์:
1. app/ai/command.py ส่วนตัวแปลงแบบกฎ parse_rules(text, vehicle_ids) -> {action, vehicle_id, reason}
   action: deactivate_vehicle, activate_vehicle, replan, unknown รองรับภาษาไทยหลายแบบ เช่น "คนขับรถคันที่สองลาป่วย", "รถคัน 2 กลับมาแล้ว", "จัดเส้นทางใหม่", "รถกระบะ 1 เสีย", "วันนี้ฝนตก"
   (รอบ W3 จะทำเป็น AI pipeline ผ่าน provider.call ของเลน A-ai ตอนนี้ยังไม่ต้อง)
2. app/services/dashboard.py ฟังก์ชันบริสุทธิ์ build(plan, requests, vehicles, d) -> dict ที่หน้า /admin/dispatch ใช้:
   ตัวเลขสรุป (จุด รถ ระยะ สั้นลงกี่ %), checks, เส้นของแผนที่ (ช่วงรับเส้นทึบ ช่วงส่งโรงงานเส้นประ), หมุดโรงงานมีเวลาถึงและ กก.,
   ตารางคำขอ (นัดรับ สมาชิก ถุง กก. รถ/ลำดับ สถานะ ไม่มีพิกัดดิบ), รายการกรณีต้องตรวจ (ธง) ของวันนั้น
   รอบ W2 จะเติมส่วนที่อ่านฐานข้อมูลในไฟล์นี้
3. tests/b_dash_check.py: parse_rules ถูกทั้ง 5 ประโยค, build กับแผนตัวอย่างคืนตัวเลขและเส้นถูก
   รัน: docker run --rm -v "${PWD}:/w" -w /w python:3.12-slim python tests/b_dash_check.py
ห้ามสร้างหรือแก้ไฟล์อื่น จบแล้วรายงานผลการรันตามจริง ทำรายการ /check (ข้ามข้อ docker compose)
