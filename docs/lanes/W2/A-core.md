# W2 · A-core — คนขับรับของ (backend)

เครื่อง A เลน A-core รอบ W2
อ่าน docs/starter-prompt.md ข้อ 6 (ฝั่งคนขับ) และ 9 (รายการงาน ป้ายใหม่ รับทราบ) ก่อน
1. app/services/driver.py + endpoint ทั้งหมดของ driver.py ใน contract:
   route?date= คืน stops (is_new, date_label), dates[] (จำนวนงานและงานใหม่ต่อวัน), new_count และแผนเส้นทางของรถตัวเอง (dispatch.latest_plan)
   confirm: QR YK1 หรือรหัส 6 ตัว ตรวจระยะตามเกณฑ์, ปฏิเสธ QR ของจุดอื่นพร้อมบอกว่าเป็นของคำขอไหน, ห้ามก่อนวันนัด (409), แจ้งเตือนสมาชิก driver_arrived
   pickup: ต้องตรวจครบทุกถุง (พบ/ไม่พบ, ของไม่ตรง, น้ำหนักจริง) คิดแต้ม = น้ำหนักจริง × 10 ติดธง แล้วเรียก training.mark_verified, dropoff.sync(รถ, วัน),
   dispatch.replan ด้วย bg.spawn (ไม่รอ) แจ้งเตือนสมาชิก picked (กก. แต้ม) · ack ของงานเดียวและทั้งวัน (driver_ack_vehicle)
   คนขับเห็นและแก้ได้เฉพาะงานของรถตัวเอง
2. tests/a_driver.mjs (A-flow เขียนไว้ใน W1 ตามสัญญา) รันให้ผ่าน ถ้าข้อไหนขัดกับ contract.md ให้แก้สคริปต์ได้และบอกในรายงานว่าแก้ข้อไหนเพราะอะไร
3. แก้บั๊กใน app/core, notify.py, seed.py ที่เลนอื่นขอไว้ใน docs/handoff/*.md (ถ้ามี) แก้ให้น้อยที่สุดและห้ามเปลี่ยนชื่อฟังก์ชันใน Core API
ยังไม่มี dispatch และ dropoff ของจริงใน worktree นี้ (B-route, B-drop ทำอยู่) เรียกผ่าน stub ได้ ห้ามทำหน้าเว็บ (A-ui ทำในรอบ W3)
จบแล้วทำรายการ /check
