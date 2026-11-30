# W1 · A-ai — ชั้น AI (ยังไม่ต่อ HTTP)

เครื่อง A เลน A-ai รอบ W1
อ่าน steering ทั้งหมด และ docs/starter-prompt.md ข้อ 3 และ 10 (เฉพาะสวิตช์ enabled/local/cloud และโหมดกรอกเอง) ก่อน
Core API (config, db, events) ยังไม่มีใน worktree นี้ (เลน A-core ทำอยู่) เขียนเรียกตามชื่อใน contract.md
สร้างให้ครบ:
1. app/ai/provider.py ตาม contract: Ollama /api/chat ช่อง format = JSON schema, Claude Structured Outputs, ผลจำลอง (mock), คิวทีละ 1,
   บันทึก ai_calls (รวม trace_id, step, summary), status() ที่บอกปัญหาและวิธีแก้เป็นภาษาไทย, ปิด local แล้วต้องไม่ลอง Ollama และไม่มีข้อความผิดพลาด
   mock ใช้ได้เฉพาะเมื่อ AI_PROVIDER=mock ตรง ๆ (สำหรับสคริปต์ทดสอบ) เลือกเองแล้วไม่มี AI ให้คืน mode "manual" ห้ามตกไป mock (กติกาห้ามข้อมูลผลลัพธ์ปลอม)
2. app/ai/settings.py (kv ai_settings + ค่าเริ่ม), app/ai/vision.py (schema จาก pydantic model เดียว + ตรวจผลซ้ำตามข้อ 3, analyze_photo ตาม contract, ปิด AI ทั้งหมดคืน mode "manual"),
   app/ai/jobs.py (start/get/sse ตาม contract ส่ง SSE ai_job ระหว่างทำ), app/ai/training.py เป็น stub (หัวไฟล์ "stub — เจ้าของจริงคือ A-ai รอบ W3")
3. tests/a_ai_check.py ทดสอบส่วนที่ไม่พึ่งฐานข้อมูล: แปลง/ตรวจ JSON ของ vision, mock คืนผลตาม schema, สวิตช์ปิด local แล้วไม่เรียก Ollama
   และถ้า Ollama ในเครื่องตอบ (http://localhost:11434) ให้อ่านรูปใน samples/ 1 รูปจริง
   รัน: docker run --rm -v "${PWD}:/w" -w /w --add-host host.docker.internal:host-gateway python:3.12-slim sh -c "pip install -q -r requirements.txt && python tests/a_ai_check.py"
   (ส่วนที่ต้องใช้ db ให้ทำตัวแทนชั่วคราวภายในไฟล์ทดสอบเท่านั้น ห้ามสร้างไฟล์ใน app/core)
ห้ามสร้าง router หรือหน้าเว็บ (รอบ W2) จบแล้วรายงานผลตามจริง ทำรายการ /check
