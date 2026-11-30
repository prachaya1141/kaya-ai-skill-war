# W3 · B-dash — สั่งงานผู้จัดรถเป็น AI pipeline + ภาพรวมผู้ดูแล + การ์ดการเงิน

เครื่อง B เลน B-dash รอบ W3
อ่าน product.md กติกาข้อ 1–2, contract.md (ai/command.py run_command, provider.call) และ docs/starter-prompt.md ข้อ 4, 7, 11 ก่อน
1. รัน tests/b_dispatch.mjs บนโค้ดที่รวมแล้ว แก้ข้อที่ไม่ผ่านในไฟล์ของเลนนี้
2. app/ai/command.py run_command(text, d, user_id) ตาม contract ภายใต้ trace_id เดียว (บันทึก ai_calls ทุกขั้นแบบเดียวกับ pipeline ของ A-ai):
   classify: provider.call แปลงเป็น {action, vehicle_id, reason} (ถ้า AI ใช้ไม่ได้ใช้ parse_rules mode "rules" ห้ามใช้ mock)
   → retrieve: สถานะรถทุกคัน แผนของวันนั้น จำนวนจุดต่อคัน (จากฐานข้อมูล provider "db")
   → generate: provider.call อธิบายผลกระทบเป็นภาษาไทย (เช่น "ปิดรถคัน 2 → 9 จุดต้องย้ายไปคัน 1 อาจเกินความจุ") โดยส่งตัวเลขที่โค้ดคำนวณให้ ห้าม LLM คิดตัวเลข
   POST /api/admin/command คืนคำสั่งที่เสนอ + คำอธิบาย + trace_id **ยังไม่ทำตาม** · POST /api/admin/command/confirm (เพิ่มใน admin.py) ผู้ดูแลกดยืนยันแล้วจึงเปลี่ยนสถานะรถและ replan
3. ใน admin/Dispatch.tsx: กล่องสั่งงานแสดงคำสั่งที่เสนอ + คำอธิบาย + ปุ่มยืนยัน/ยกเลิก + AiTrace (components/AiTrace.tsx ของ A-flow ใช้ตามที่เป็น ห้ามแก้)
4. components/FinanceCard.tsx (GET /api/admin/finance?date=) ใส่ใน /admin/dispatch และหน้า admin/Overview.tsx (/admin): ตัวเลขของวันนี้, FinanceCard, สถานะ AI จาก /api/ai/status,
   รายการต้องดูแล (คำขอและใบส่งของที่มีธง รถที่ปิดอยู่) ตัวเลขจากข้อมูลสาธิตติดป้าย "ข้อมูลสาธิต"
5. เพิ่มข้อใน tests/b_dispatch.mjs: command ไม่เปลี่ยนสถานะจนกว่าจะ confirm, trace ของ command มี 3 ขั้น
จบแล้วทำรายการ /check
