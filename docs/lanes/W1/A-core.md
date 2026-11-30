# W1 · A-core — backend กลางทั้งระบบ

เครื่อง A เลน A-core รอบ W1
อ่าน steering ทั้งหมด และ docs/starter-prompt.md ข้อ 1, 2, 13, 14 ก่อนเขียนโค้ด
เลนอื่นกำลังเขียนโค้ดที่เรียก Core API ใน contract.md อยู่ ชื่อฟังก์ชันและพารามิเตอร์ต้องตรงตาม contract ทุกตัว
สร้างตามลำดับ commit ทุกข้อที่รันได้:
1. app/core: config (env() อ่าน .env สดตาม mtime), db (สร้างทุกตารางใน contract.md + migrate, q/one/run/tx/kv_get/kv_set/LOCK), security (PBKDF2 + token hash),
   events (SSE hub, publish ตาม contract), clock, errors, bg.spawn และ app/domain/constants.py, sample_config.py ตาม docs ข้อ 13 (รวม CO2E_PER_KG กำกับ "ค่าตัวอย่าง ประมาณการ ไม่ใช่คาร์บอนเครดิต")
2. app/api/deps.py และ general.py: endpoint ทั้งหมดของ general.py ใน contract รวม GET /api/meta ที่มี dates 7 วัน (วันนี้ถึงอีก 6 วัน) และเข้าสู่ระบบ 4 บทบาท + ?as=
3. app/services/notify.py ของจริง และ stub ของ dispatch.py, dropoff.py, demo_today.py, knowledge.py (search คืน [] และ material_context คืนข้อมูลวัสดุจากตาราง materials) ตาม contract (หัวไฟล์เขียน "stub — เจ้าของจริงคือ <เลน> รอบ <W>")
   ห้ามสร้างไฟล์ใน app/ai/ (เลน A-ai ทำอยู่ รวมถึง stub training.py) ให้ seed และ service เรียก app.ai.training แบบ import ภายในฟังก์ชันและข้ามถ้ายังไม่มี
4. app/main.py: lifespan (seed ครั้งแรก), แปลง AppError เป็น {"detail"}, ลงทะเบียน router ทุกไฟล์ในรายการ router ของ contract (ไฟล์ที่ยังไม่มีงานเป็น APIRouter ว่าง) และเสิร์ฟ SPA
   หลังรอบนี้ห้ามใครแก้ main.py จึงต้องครบทุกไฟล์ตั้งแต่ตอนนี้
5. seed.py + catalog.py ตามข้อ 13 (**ห้าม seed ผลของ AI** เช่น ai_json คำแนะนำ หรือ pickup_checks คำขอตัวอย่างกรอกถุงแบบ "กรอกเอง" และมี is_demo=1): บัญชีทุกบัญชี (รหัส demo1234), วัสดุ, รถ 2 คัน, คู่ค้า 5 ราย + ราคา 60 วัน, คำขอวันนี้ 20 รายการ (pending) และคำขอล่วงหน้า
   POST /api/admin/reset ใน admin.py (เพิ่ม kv data_version ตาม contract, เรียก dispatch.replan วันนี้แล้ว demo_today.finish_today)
6. tests/lib.mjs ตาม contract และ tests/a_foundation.mjs (login ทุกบทบาท, meta มี 7 วัน, notifications, ?as=, เกณฑ์ 1 วินาทีไม่ใช้กับ reset)
ผ่านเมื่อ: `docker compose up -d --build` แล้ว /api/version, /api/meta ตอบ, `node tests/a_foundation.mjs` ผ่าน (หน้าเว็บยังเป็นของ W0 ไม่เป็นไร เลน A-ui ทำอยู่)
อย่าเขียนตรรกะของรอบอื่น จบแล้วทำรายการ /check
