# W2 · A-ui — QrConfirm + NavPage (สองเครื่องใช้ร่วมกันในรอบ W3)

เครื่อง A เลน A-ui รอบ W2
อ่าน docs/starter-prompt.md ข้อ 6 (การยืนยันจุดด้วย QR) และ 9 ก่อน
1. components/QrConfirm.tsx ตาม props ใน contract: กล้อง (jsQR) / แนบรูป QR / พิมพ์รหัส 6 ตัว + เลือกตำแหน่งรถ 3 แบบ (จำลองที่หมุด, จำลองห่าง 300 ม., GPS จริง)
   ตรวจ prefix (YK1 หรือ YKD1) ก่อนส่ง แสดงข้อความผิดพลาดจาก API เป็นภาษาไทย ปุ่มใหญ่ใช้บนมือถือได้
2. pages/driver/NavPage.tsx: export NavView({target}) ใช้ซ้ำได้ (เลน B-drop จะใช้ในหน้า nav-drop) และ default export หน้า /driver/nav/:id ที่โหลดจุดจาก GET /api/driver/stops/{id}
   เส้นทางจาก OSRM สาธารณะ ถ้าใช้ไม่ได้ให้ลากเส้นตรงพร้อมป้าย "เส้นทางโดยประมาณ" และปุ่มเปิด Google Maps
3. NotificationBell.tsx: toast เมื่อได้ SSE notify + Notification API ของเบราว์เซอร์ (ขออนุญาตเมื่อกดเท่านั้น), icons ที่ต้องใช้เพิ่ม
ห้ามสร้างเส้นทางหรือหน้าทดลองใหม่ (App.tsx ห้ามแก้) QrConfirm จะถูกใช้จริงในรอบ W3 รอบนี้ตรวจด้วย build และ type ให้ผ่าน
ผ่านเมื่อ: build ผ่าน, smoke_pages.mjs ผ่าน, เปิด /driver/nav/<id ของคำขอตัวอย่าง>?as=driver1 แล้วเห็นแผนที่
ห้ามแก้หน้าอื่นของคนขับ (RoutePage, StopPage ทำในรอบ W3) จบแล้วทำรายการ /check
