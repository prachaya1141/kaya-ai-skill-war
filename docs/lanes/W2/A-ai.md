# W2 · A-ai — AI pipeline ตอนแจ้งรับ (classify → retrieve → generate) + API อ่านรูป

เครื่อง A เลน A-ai รอบ W2 (เลนเดียวที่ .env ใช้ AI จริง) — งานนี้คือคะแนน AI Integration Depth 25%
อ่าน product.md กติกาข้อ 1–2, contract.md (ai/pipeline.py, services/knowledge.py, ai_calls) และ docs/starter-prompt.md ข้อ 3 และ 10 ก่อน
1. app/ai/pipeline.py run_intake(photo_id, user_id) ตาม contract ทำ 3 ขั้นภายใต้ trace_id เดียว:
   - classify: vision.analyze_photo นับถุง วัสดุ จำนวน (ของ W1)
   - retrieve: knowledge.material_context(วัสดุที่พบ) ได้ราคา รับ/ไม่รับ โรงงานปลายทาง + knowledge.search(ข้อความจากผล classify) ได้ข้อมูลอ้างอิง
     (W2 knowledge.py ของจริงอยู่ที่เลน B-admin ใช้ stub ไปก่อน และต้องทำงานได้ถ้า search คืน [])
   - generate: provider.call เขียนคำแนะนำภาษาไทยสั้น ๆ ต่อวัสดุ (เตรียมอย่างไร ชิ้นไหนไม่รับเพราะอะไร ไปโรงงานไหน) โดยส่งตัวเลขที่โค้ดคำนวณแล้ว (est_kg, est_value) เข้าไป
     schema บังคับ: ห้าม LLM สร้างตัวเลขใหม่ ตรวจผลซ้ำว่าตัวเลขในคำตอบตรงกับที่ส่งไป ถ้าไม่ตรงให้ใช้ข้อความแบบแม่แบบจากโค้ดและติดป้าย
   ทุกขั้นบันทึก ai_calls (trace_id, step, model, duration_ms, summary) แม้ขั้น retrieve ที่ไม่เรียก LLM (provider = "db")
   ส่ง SSE ai_job พร้อมชื่อขั้นระหว่างทำ · AI ปิดหรือใช้ไม่ได้: classify คืน mode "manual" และ generate ใช้ข้อความแม่แบบ พร้อมบอกเหตุผล (ห้ามใช้ mock)
2. app/services/photos.py save_upload และ router analyze.py ตาม contract (POST /api/analyze เริ่ม pipeline เป็น job) และใน ai_admin.py:
   GET /api/ai/traces/{trace_id} (เจ้าของหรือผู้ดูแล) คืนทุกขั้นเรียงตามเวลา · GET /api/admin/ai/traces (ล่าสุด 30) · GET|PUT /api/admin/ai-settings
3. tests/a_ai.mjs: วิเคราะห์รูปใน samples/ ผ่าน API ได้ผลครบ 3 ขั้นและ trace มี 3 แถว, SSE ส่งชื่อขั้น, ปิด AI แล้วได้ manual (ไม่ใช่ mock), คนอื่นเปิดรูปหรือ trace ของสมาชิกไม่ได้
ทดสอบกับ Ollama gemma4:12b จริง 1 รูป บอกเวลาของแต่ละขั้นในรายงาน ห้ามทำหน้าเว็บ (A-flow ทำอยู่) จบแล้วทำรายการ /check
