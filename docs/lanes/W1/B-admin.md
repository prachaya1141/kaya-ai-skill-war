# W1 · B-admin — ข้อมูลอ้างอิงสำหรับขั้น retrieve + สคริปต์ทดสอบล่วงหน้า

เครื่อง B เลน B-admin รอบ W1
อ่าน steering ทั้งหมด (โดยเฉพาะกติกาข้อ 1–2 ใน product.md) และ docs/starter-prompt.md ข้อ 3, 5, 11 ก่อน
1. app/knowledge/ ข้อมูลอ้างอิงแบบคงที่ (กติกาการแข่งอนุญาต static reference data) เป็นไฟล์ markdown สั้น ๆ 1 หัวข้อต่อไฟล์ มี front matter `title`, `materials` (รหัสวัสดุใน contract), `source`:
   - วิธีเตรียมวัสดุแต่ละชนิดก่อนส่งรีไซเคิล (PET, HDPE, กล่อง, กระดาษ, กระป๋อง, แก้ว ฯลฯ) และของที่ไม่รับพร้อมเหตุผล
   - ข้อมูลเขตทดลองจาก docs/reference/yaek-took-pilot-districts.html (สรุปเป็นข้อความ บอกที่มาว่าไฟล์นี้)
   - ข้อมูลอื่นที่อยู่ใน docs/starter-prompt.md
   เขียนเฉพาะข้อเท็จจริงที่มีที่มา ถ้าไม่แน่ใจให้เขียนกว้าง ๆ และระบุ source ว่า "แนวทางทั่วไป" ห้ามแต่งตัวเลขสถิติ
   app/knowledge/index.json รายการไฟล์ + title + materials (รอบ W2 เลนนี้จะเขียน services/knowledge.py ค้นจากไฟล์เหล่านี้)
2. สคริปต์ทดสอบจาก contract.md ล่วงหน้า (ใช้ tests/lib.mjs ตาม contract แม้ยังไม่มีใน worktree นี้ ตรวจตามสัญญาเท่านั้น):
   tests/b_dispatch.mjs: reset แล้วรถ 2 คันรับครบ 20 จุด, ปิดรถ 1 คันแล้วมี dropped, แผนพรุ่งนี้แยกจากวันนี้, สมาชิกแจ้งรับแล้วผู้ดูแลได้ SSE request_created ทันทีและ plan_updated ภายใน 10 วินาที
   tests/b_dropoff.mjs: ส่งมอบก่อนยืนยันไม่ได้, QR ของใบอื่นถูกปฏิเสธ, ยอดเงิน = น้ำหนักที่ชั่ง × ราคา (ปัดครึ่งขึ้น), น้ำหนักต่างเกิน 5% ติดธง, คำขอเป็น delivered เมื่อส่งครบ, finance ตรงกับใบส่งของ, คู่ค้ายืนยันยอดได้
ผ่านเมื่อ: index.json อ่านได้ และ `node --check` ผ่านทั้งสองสคริปต์ จบแล้วทำรายการ /check (ข้ามข้อ docker)
