# W2 · B-drop — ส่งโรงงาน + รับเงิน (backend)

เครื่อง B เลน B-drop รอบ W2
อ่าน docs/starter-prompt.md ข้อ 11 ก่อน
1. แทน stub dropoff.sync ด้วยของจริง และเขียน app/services/dropoff.py ทั้งหมดโดยใช้ฟังก์ชันใน loads.py (W1):
   sync(vehicle_id, d) สร้าง/อัปเดตใบส่งของ (dropoffs + dropoff_items + dropoff_requests) แยกตามปลายทาง
   driver_list, confirm (QR YKD1 หรือรหัส + ตรวจระยะจากหมุดปลายทาง, ห้ามส่งมอบก่อนยืนยัน), receive (น้ำหนักที่ชั่งรายวัสดุ × ราคาคู่ค้าล่าสุด ปัดครึ่งขึ้น,
   ธง weight_diff / no_price / credit / scan_far, คำขอเป็น delivered เมื่อส่งครบทุกปลายทาง, จัดเส้นทางใหม่ด้วย bg.spawn), ack ของคู่ค้า, finance(date), deliver (ทางสำรอง: ส่งทั้งหมดที่ศูนย์ ยกเลิกใบที่ค้าง ไม่มีการรับเงิน)
2. router dropoff.py ทุก endpoint ใน contract (คนขับเห็นเฉพาะรถตัวเอง คู่ค้าเห็นเฉพาะของตัวเอง finance ผู้ดูแลเท่านั้น)
   แจ้งเตือน: คู่ค้า dropoff_incoming / dropoff_arrived / dropoff_received, ผู้ดูแล (รับเงิน), สมาชิก (ส่งถึงปลายทาง), คนขับ dropoff_ack
3. app/services/dropoff_selftest.py รันด้วย `docker compose exec app python -m app.services.dropoff_selftest`:
   เตรียมข้อมูลเองในฐานข้อมูล (ตั้งคำขอตัวอย่างเป็น picked พร้อม actual_kg) → sync → confirm → receive แล้วตรวจยอดเงิน ธง delivered และ finance
4. tests/b_dropoff.mjs (B-admin เขียนไว้ใน W1) รันข้อที่รันได้ ข้อที่ต้องให้คนขับรับของก่อน (A-core ทำ pickup อยู่) รายงานว่า "รอรวมงาน"
ห้ามทำหน้าเว็บ (รอบ W3) จบแล้วทำรายการ /check
