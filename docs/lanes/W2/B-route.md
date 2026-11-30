# W2 · B-route — จัดรถตามวัน (dispatch ของจริง)

เครื่อง B เลน B-route รอบ W2
อ่าน docs/starter-prompt.md ข้อ 5, 8 (แผนแยกตามวัน), 9 (แจ้งเตือนคนขับ) และ 12 ก่อน
1. แทน stub ใน app/services/dispatch.py ด้วยของจริง:
   replan(reason, d, notify_drivers) อ่านคำขอของวันนั้น เรียก planner.solve_in_process แล้ว add_dropoff_legs ตามของบนรถ
   (ของที่จะรับตามแผน + ของที่รับแล้วยังไม่ส่ง ใช้ปลายทางจาก materials.factory) บันทึก plans(date) อัปเดต requests.vehicle_id/seq/eta_min
   ส่ง SSE plan_updated และแจ้งเตือน job_new ถึงคนขับ "งานใหม่ #เลข · <วันนี้/พรุ่งนี้ วันที่> เวลา <ช่วงนัด>" (เกิน 3 งานรวมเป็นอันเดียว ไม่แจ้งงานที่ driver_ack_vehicle ตรงกับรถแล้ว)
   latest_plan(d), replan_all() สำหรับวันนี้และวันล่วงหน้าที่มีคำขอ (วันล่วงหน้าใช้เวลาคิด 1 วินาที)
   ทำตามกติกา data_version ใน contract.md: ถ้ามี reset ระหว่างคิด ทิ้งผล ไม่บันทึก ไม่แจ้งเตือน และบันทึกแผนภายใต้ db.LOCK (ผลซ้อม: แผนเก่าทับข้อมูลใหม่และคนขับได้แจ้งเตือนเกิน)
   replan ที่ถูกเรียกซ้อนกันสำหรับวันเดียวกันให้รอคิว ไม่คิดพร้อมกัน
2. app/services/dispatch_selftest.py รันด้วย `docker compose exec app python -m app.services.dispatch_selftest`:
   reset ข้อมูลตัวอย่าง → replan วันนี้รับครบ 20 จุดด้วยรถ 2 คัน, ปิดรถ 1 คันแล้วมี dropped, แผนพรุ่งนี้แยกจากวันนี้,
   reset ระหว่าง replan (สั่ง replan ใน thread แล้ว reset ทันที) แล้วแผนเก่าไม่ถูกบันทึกและไม่มีแจ้งเตือนเกิน
ห้ามแก้ admin.py (B-dash ทำ endpoint อยู่) จบแล้วทำรายการ /check (ใช้ selftest แทนสคริปต์ .mjs)
