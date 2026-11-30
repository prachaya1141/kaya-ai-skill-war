# W2 (10:57–11:45) — ใครเป็นเจ้าของไฟล์ไหน · รอบนี้ได้ AI pipeline + ฟีเจอร์หลัก

ก่อนเริ่ม: รัน scripts\sync.ps1 (ชุด 3: ทั้งสองเครื่องเห็น hash เดียวกัน)

| เลน | ไฟล์ |
|---|---|
| A-core | app/api/routers/driver.py, app/services/driver.py, tests/a_driver.mjs, app/core/* (แก้บั๊กเท่านั้น), app/services/notify.py, seed.py |
| A-ui | frontend/src/components/QrConfirm.tsx, icons.tsx, NotificationBell.tsx, frontend/src/pages/driver/NavPage.tsx, tests/smoke_pages.mjs |
| A-ai | app/ai/* (ยกเว้น command.py), app/api/routers/analyze.py, app/api/routers/ai_admin.py, app/services/photos.py, tests/a_ai.mjs |
| A-flow | app/services/pickup_request.py, app/api/routers/member.py, frontend/src/pages/member/*, frontend/src/components/AiTrace.tsx, tests/a_member.mjs |
| B-route | app/services/planner.py, app/services/dispatch.py, app/services/dispatch_selftest.py |
| B-dash | app/services/dashboard.py, app/api/routers/admin.py, app/ai/command.py, frontend/src/pages/admin/Dispatch.tsx, tests/b_dispatch.mjs |
| B-drop | app/services/loads.py, app/services/dropoff.py, app/services/dropoff_selftest.py, app/api/routers/dropoff.py, tests/b_dropoff.mjs |
| B-admin | app/services/knowledge.py, app/knowledge/** |

ทุกเลนเป็นเจ้าของ frontend/src/lib/types/<เลน>.ts และ docs/handoff/<เลน>.md ของตัวเองเสมอ
ไฟล์ร่วมที่ห้ามทุกเลนแก้: app/main.py, frontend/src/App.tsx, lib/api.ts auth.tsx hooks.ts types.ts, components/ui.tsx Shell.tsx MapView.tsx, requirements.txt, package.json
งานที่ต้องรอเลนอื่นในรอบเดียวกัน: pipeline ของ A-ai เรียก knowledge.py ของ B-admin (ใช้ stub ไปก่อน) · หน้าสมาชิกเรียก /api/analyze ของ A-ai · คนขับรับของเรียก dispatch/dropoff ของเครื่อง B → ทดสอบเต็มหลังรวมงาน
รวมงานรอบนี้: 11:45–11:52 แล้วตรวจด้วยตา: แท็บสมาชิกแนบรูปเห็น 3 ขั้นของ AI แล้วแจ้งรับ → แท็บ /admin/dispatch?as=admin เห็นหมุดใหม่โดยไม่รีเฟรช
