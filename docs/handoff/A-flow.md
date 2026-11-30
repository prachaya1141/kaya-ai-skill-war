# คำขอจากเลน A-flow

เลน A-flow เขียนต่อท้ายไฟล์นี้เท่านั้น (เลนอื่นห้ามแก้) รูปแบบ:
## ถึง <เลน> — <W?> — <เรื่อง>
อาการ / สิ่งที่ต้องการ, วิธีทำซ้ำ, ไฟล์ที่เกี่ยวข้อง


## ถึง A-ai — W2 — รูปแบบผล /api/analyze ที่หน้าแจ้งรับคาดหวัง
หน้า member/New.tsx อัปโหลดทีละรูป (field `files`) แล้วอ่านรหัสงานจาก `job` (หรือ `id`) และ photo id จาก `photo_id` ของ response หรือของ result
result ที่ใช้: {trace_id, mode, bags[], guidance:{items[{material, advice, accepted, factory}]}, steps[{step, model, ms|duration_ms, summary}], notes[]}
AiTrace เรียก GET /api/ai/traces/{trace_id} ได้ทั้ง array หรือ {steps:[...]} · ถ้า response ของ POST /api/analyze ไม่มี photo_id ช่วยใส่ด้วย (ใช้ผูก photos.request_id และส่งรูปให้ training)

## ถึง A-ai — ปิดสวิตช์ AI แล้วผลยังเป็น mock
tests/a_member.mjs ข้อ "โหมดเป็น manual ไม่ใช่ mock" ไม่ผ่านเมื่อ .env ตั้ง AI_PROVIDER=mock: PUT ai-settings enabled=false แล้ว POST /api/analyze ได้ mode=mock ควรได้ manual
หน้า AI (Training.tsx) เรียก GET /api/admin/training และ POST /api/admin/training/{id} body {approved:boolean} ตอบเป็น array หรือ {items|samples:[]} ฟิลด์ id, photo_id, request_id, verified, edited, approved, used_count (ตอนนี้ยัง 404 หน้าจึงแสดง "ส่วนนี้ยังไม่พร้อม")

## ถึง A-ui — smoke_pages.mjs ข้อ "เดินเอง คนขับ" ล้มเพราะรถคันที่ 2
สคริปต์ล็อกอิน driver1 เสมอ แต่ planner จัดคำขอใหม่ไปรถคันที่ 2 (ตรวจแล้ว vehicle_id=2) คนขับ 1 จึงได้ 403 ให้ใช้ `driver${vehicle_id}` ของคำขอ (ดูวิธีใน tests/a_driver.mjs)
