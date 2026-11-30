# W2 · B-dash — แดชบอร์ดจัดรถ (API + หน้า /admin/dispatch)

เครื่อง B เลน B-dash รอบ W2
อ่าน docs/starter-prompt.md ข้อ 4 และ 7 (ส่วนแดชบอร์ดจัดรถ) ก่อน
1. เติม app/services/dashboard.py ส่วนที่อ่านฐานข้อมูล (ใช้ build จาก W1) และ endpoint ของ admin.py ใน contract (คง POST /api/admin/reset ของ A-core ไว้ตามเดิม):
   GET /api/admin/dashboard?date=, POST /api/admin/replan?date=, POST /api/admin/vehicles/{id} (เปิด/ปิดรถ + เหตุผล แล้ว replan),
   POST /api/admin/command (ใช้ parse_rules ไปก่อน ตอบพร้อมป้าย "ไม่ใช่ AI" รอบ W3 ค่อยทำเป็น AI pipeline) — ผู้ดูแลเท่านั้น
2. หน้า admin/Dispatch.tsx: แถบเลือกวัน, ตัวเลขสรุป (จุด รถ ระยะ สั้นลงกี่ %), การ์ดตรวจแผน (พื้นแดงเมื่อมีปัญหา),
   แผนที่ (เส้นทึบช่วงรับ เส้นประช่วงส่งโรงงาน หมุดโรงงานมีเวลาถึงและ กก.) หัวแผนที่บอกจำนวนจุดและเส้นทาง, กล่องสั่งงานภาษาพูด, สวิตช์เปิด/ปิดรถ,
   การ์ดกรณีต้องตรวจของวันที่เลือก, ตารางคำขอ (นัดรับ สมาชิก ถุง กก. รถ/ลำดับ สถานะ ไม่แสดงพิกัดดิบ) แตะแถวหรือปุ่ม "คำขอล่าสุด" แล้วแผนที่บินไปที่หมุดและเปิด popup
   หน้าอัปเดตเองเมื่อได้ SSE plan_updated หรือ request_created (useLive)
3. tests/b_dispatch.mjs (B-admin เขียนไว้ใน W1) รันให้ผ่าน ข้อที่ต้องใช้ POST /api/requests ของ A-flow ให้รายงานว่า "รอรวมงาน" ถ้าข้อไหนขัด contract แก้สคริปต์ได้และบอกเหตุผล
dispatch ของจริงอยู่ที่เลน B-route ในรอบนี้ ถ้ายังเป็น stub ให้หน้าแสดงสถานะ "ยังไม่มีแผน" โดยไม่ล้ม จบแล้วทำรายการ /check
