# W2 · B-admin — ขั้น retrieve ของ AI pipeline (knowledge.py)

เครื่อง B เลน B-admin รอบ W2 — ขั้นนี้ทำให้ pipeline ไม่ใช่การเรียก API ครั้งเดียว
อ่าน product.md กติกาข้อ 1–2 และ contract.md (services/knowledge.py) ก่อน
1. แทน stub app/services/knowledge.py ด้วยของจริงตาม contract (ห้ามเปลี่ยนชื่อหรือรูปแบบที่คืน เลน A-ai เรียกอยู่):
   search(text, materials=(), k=4): ค้นไฟล์ใน app/knowledge/ แบบคะแนนคำซ้อน (tokenize ภาษาไทยแบบง่าย: ตัดด้วยช่องว่างและ n-gram 2–3 ตัวอักษร) + เพิ่มคะแนนเมื่อ materials ตรง
     โหลด index ครั้งเดียวแล้วเก็บในหน่วยความจำ ตอบภายใน 50 ms ห้ามเพิ่มไลบรารี
   material_context(materials): จากตาราง materials, partners, partner_prices ล่าสุด → {material: {name_th, price_per_kg, accepted, factory, partner, rule}} (rule จากไฟล์ knowledge ของวัสดุนั้น)
2. เติม app/knowledge/ ให้ครอบคลุมทุกวัสดุใน contract (ไฟล์ละหัวข้อ มี source) และอัปเดต index.json
3. ฟังก์ชัน selftest() ใน knowledge.py รันด้วย `docker compose exec app python -c "from app.services import knowledge; knowledge.selftest()"` ตรวจ: search("ขวดน้ำพลาสติกใส", ["PET"]) ได้ไฟล์ PET อันดับแรก, ทุกวัสดุมี material_context ครบ, เวลาเฉลี่ยต่อครั้งต่ำกว่า 50 ms
ห้ามแก้ไฟล์ใน app/ai/ (เลน A-ai ทำ pipeline อยู่) จบแล้วทำรายการ /check
