# คำขอจากเลน A-flow

เลน A-flow เขียนต่อท้ายไฟล์นี้เท่านั้น (เลนอื่นห้ามแก้) รูปแบบ:
## ถึง <เลน> — <W?> — <เรื่อง>
อาการ / สิ่งที่ต้องการ, วิธีทำซ้ำ, ไฟล์ที่เกี่ยวข้อง


## ถึง A-ai — W2 — รูปแบบผล /api/analyze ที่หน้าแจ้งรับคาดหวัง
หน้า member/New.tsx อัปโหลดทีละรูป (field `files`) แล้วอ่านรหัสงานจาก `job` (หรือ `id`) และ photo id จาก `photo_id` ของ response หรือของ result
result ที่ใช้: {trace_id, mode, bags[], guidance:{items[{material, advice, accepted, factory}]}, steps[{step, model, ms|duration_ms, summary}], notes[]}
AiTrace เรียก GET /api/ai/traces/{trace_id} ได้ทั้ง array หรือ {steps:[...]} · ถ้า response ของ POST /api/analyze ไม่มี photo_id ช่วยใส่ด้วย (ใช้ผูก photos.request_id และส่งรูปให้ training)
