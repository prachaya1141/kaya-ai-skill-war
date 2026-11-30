# W3 · A-ui — หน้าคนขับฝั่งรับของ

เครื่อง A เลน A-ui รอบ W3
อ่าน docs/starter-prompt.md ข้อ 6 (ฝั่งคนขับ) และ 9 (รายการงาน ป้ายใหม่ รับทราบ) ก่อน backend ของคนขับรวมเข้ามาแล้วจาก W2
1. driver/RoutePage.tsx (/driver): แถบเลือกวันพร้อมจำนวนงานใหม่, แถบ "มีงานใหม่ N จุด" + ปุ่มรับทราบทั้งหมด, แผนที่เส้นทางของรถตัวเอง (MapView), รายการงานเรียงตามลำดับมีป้าย "ใหม่"
   อัปเดตเองเมื่อได้ SSE plan_updated หรือ notify kind job_new · ลิงก์ไป /driver/deliver เมื่อมีของบนรถ
2. driver/StopPage.tsx (/driver/stop/:id) 2 ขั้น: ยืนยันจุดด้วย QrConfirm (expectedPrefix YK1) → ตรวจรับรายถุง (พบ/ไม่พบ, ของไม่ตรง, น้ำหนักจริง) แล้วกดยืนยันรับของ
   แสดงถุงตามที่สมาชิกแจ้งพร้อมป้ายที่มา (ผลจาก AI / กรอกเอง) ปุ่มใหญ่ใช้บนมือถือได้ ปุ่มนำทางไป /driver/nav/:id
3. tests/smoke_pages.mjs ยังผ่าน และเดินเองด้วย ?as=driver1: เปิดงาน → พิมพ์รหัส 6 ตัว (ดูจาก /member/requests/:id ของสมาชิก) → ตรวจรับ → สถานะ picked
ห้ามแก้หน้าของเครื่อง B (driver/DeliverPage, DropoffPage, NavDropPage) จบแล้วทำรายการ /check
