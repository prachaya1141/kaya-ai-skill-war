# W2 · A-flow — แจ้งรับด้วยรูป (คำขอ + หน้าสมาชิก + แผง "AI ทำงานอย่างไร")

เครื่อง A เลน A-flow รอบ W2
อ่าน product.md กติกาข้อ 1–3, docs/starter-prompt.md ข้อ 3, 6 (ส่วนสร้างคำขอ ธง ป้ายถุง QR) และ 8 (ฝั่งสมาชิก) ก่อน
1. เติม app/services/pickup_request.py ส่วนที่บันทึกฐานข้อมูล (ใช้ฟังก์ชันคำนวณจาก W1) และ router member.py ตาม contract:
   POST /api/requests คำนวณ est_kg est_value units flags code6 ป้ายถุง บันทึก requests + bags แล้ว **ตอบทันที** ส่ง SSE request_created
   แล้ว bg.spawn(dispatch.replan, เหตุผล, วันที่) เรียก training.collect_from_request ส่งแจ้งเตือน request_received ถึงสมาชิก และ request_new ถึงผู้ดูแล
   GET /api/my/requests, GET /api/requests/{id} (เจ้าของ ผู้ดูแล หรือคนขับของรถนั้น), GET /api/requests/{id}/qr.svg
2. components/AiTrace.tsx ใช้ซ้ำได้ (เลนอื่นจะใช้ในหน้าผู้ดูแล): props {traceId} หรือ {steps} แสดง 3 ขั้น classify → retrieve → generate
   พร้อมโมเดล เวลา ms สรุปสั้น และสถานะระหว่างทำจาก SSE ai_job (กำลังทำขั้นไหน) ดีไซน์ให้กรรมการเข้าใจใน 5 วินาที
3. หน้า member/New.tsx 3 ขั้น: แนบรูป → POST /api/analyze เห็น AiTrace ทำงานทีละขั้น → ตรวจถุง แก้จำนวน เพิ่มถุงกรอกเอง + การ์ดคำแนะนำจากขั้น generate ต่อวัสดุ (ป้าย "ผลจาก AI")
   → วันที่ 7 วัน + ช่วงเวลา (ช่วงที่ผ่านแล้วกดไม่ได้) + หมุดบนแผนที่ + ช่องอนุญาตใช้รูปสอน AI
   member/Home.tsx แยก "นัดรับที่กำลังจะมาถึง" กับ "ประวัติ" · member/RequestDetail.tsx ไทม์ไลน์สถานะ + QR + รหัส 6 ตัว + AiTrace ของคำขอนั้น
   แสดงจำนวนที่ AI นับ (ม่วง) คู่กับจำนวนที่แก้ คำขอที่ is_demo ติดป้าย "ข้อมูลสาธิต"
4. tests/a_member.mjs (เขียนไว้ใน W1) รันให้ผ่าน ข้อที่ต้องใช้ /api/analyze ของ A-ai รายงานว่า "รอรวมงาน" ถ้าข้อไหนขัด contract แก้สคริปต์ได้และบอกเหตุผล
.env ของเลนนี้เป็น mock (สำหรับทดสอบเท่านั้น) หน้าแจ้งรับต้องใช้ได้ทั้งผล AI และโหมดกรอกเอง จบแล้วทำรายการ /check
