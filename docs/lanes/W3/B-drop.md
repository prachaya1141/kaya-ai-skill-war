# W3 · B-drop — หน้าคนขับฝั่งส่งของ + พอร์ทัลคู่ค้า

เครื่อง B เลน B-drop รอบ W3
อ่าน docs/starter-prompt.md ข้อ 11 ก่อน QrConfirm และ NavView ของ A-ui รวมเข้ามาแล้วจาก W2 (ใช้ตามที่เป็น ห้ามแก้)
1. ก่อนอื่น รัน tests/b_dropoff.mjs บนโค้ดที่รวมแล้ว (ตอนนี้คนขับรับของได้จริง) แก้ข้อที่ไม่ผ่านในไฟล์ของเลนนี้
2. driver/DeliverPage.tsx (/driver/deliver): รายการปลายทาง วัสดุ กก. ราคา ยอดประมาณ + ปุ่มนำทาง + ทางสำรองส่งที่ศูนย์ในส่วนพับท้ายหน้า (ต้องกดยืนยัน)
   driver/DropoffPage.tsx (/driver/drop/:id) 2 ขั้น: QrConfirm (expectedPrefix YKD1) → ใส่น้ำหนักรายวัสดุ + วิธีรับเงิน + เลขอ้างอิง แล้วเห็นยอดเงินและธง
   driver/NavDropPage.tsx (/driver/nav-drop/:id) ใช้ NavView จาก pages/driver/NavPage.tsx
3. partner/Home.tsx (/partner): รถที่กำลังมาส่งวันนี้ + QR (GET /api/partner/dropoffs/{id}/qr.svg) + รหัส 6 ตัว + วัสดุ กก. ยอดประมาณ, ใบรับของ + ปุ่มยืนยันยอด
   อัปเดตเองด้วย useLive (notify kind dropoff_*)
4. เดินเองด้วย ?as=driver1 และ ?as=partner1: ส่งของ 1 ใบจนคู่ค้ายืนยันยอด แล้ว /api/admin/finance มียอดเพิ่ม
build ผ่าน smoke ผ่าน จบแล้วทำรายการ /check
