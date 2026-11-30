# W3 (11:52–12:40) — ใครเป็นเจ้าของไฟล์ไหน · รอบนี้ปิดเส้นทางเดโมครบ + โจทย์เพิ่มหน้างาน

ก่อนเริ่ม: รัน scripts\sync.ps1 (ชุด 3: ทั้งสองเครื่องเห็น hash เดียวกัน)

| เลน | ไฟล์ |
|---|---|
| A-core | tests/e2e_demo.mjs, app/core/*, app/services/driver.py notify.py seed.py catalog.py, app/api/routers/general.py driver.py (แก้บั๊กและความทนทาน) |
| A-ui | frontend/src/pages/driver/RoutePage.tsx, StopPage.tsx, NavPage.tsx, components/QrConfirm.tsx, NotificationBell.tsx, tests/smoke_pages.mjs |
| A-ai | app/ai/* (ยกเว้น command.py), app/api/routers/ai_admin.py, analyze.py, tests/a_training.mjs |
| A-flow | frontend/src/pages/admin/Training.tsx (หน้า AI), frontend/src/pages/member/*, components/AiTrace.tsx, app/services/pickup_request.py, app/api/routers/member.py |
| B-route | app/services/demo_today.py, dispatch.py, demo.py, app/api/routers/admin_demo.py, frontend/src/pages/admin/Demo.tsx, tests/b_demo.mjs |
| B-dash | app/ai/command.py, app/api/routers/admin.py, app/services/dashboard.py, frontend/src/pages/admin/Dispatch.tsx, Overview.tsx, components/FinanceCard.tsx, tests/b_dispatch.mjs |
| B-drop | frontend/src/pages/driver/DeliverPage.tsx, DropoffPage.tsx, NavDropPage.tsx, frontend/src/pages/partner/Home.tsx, app/services/dropoff.py loads.py, app/api/routers/dropoff.py, tests/b_dropoff.mjs |
| B-admin | โจทย์เพิ่มหน้างาน (docs/extra-requirement.md): ไฟล์ใหม่ที่โจทย์ต้องใช้ + router ที่ว่างอยู่ (admin_ops.py, prices.py, admin_impact.py) + หน้าที่ว่างอยู่ (admin/Settings.tsx, Partners.tsx, Log.tsx, Prices.tsx, Impact.tsx), app/services/knowledge.py, app/knowledge/** |

ทุกเลนเป็นเจ้าของ frontend/src/lib/types/<เลน>.ts และ docs/handoff/<เลน>.md ของตัวเองเสมอ
ไฟล์ร่วมที่ห้ามทุกเลนแก้: เหมือน W2 (โจทย์เพิ่มที่ต้องมีเส้นทางหรือ router ใหม่ ให้ใช้ไฟล์ว่างที่ลงทะเบียนไว้แล้วในแถว B-admin)
รวมงานรอบนี้: 12:40–12:50 แล้วเดินเดโมครบเส้นทาง 4 แท็บบน hub (พอร์ต 8088):
สมาชิกแจ้งรับด้วยรูป (เห็น AI 3 ขั้น) → ผู้ดูแลเห็นบนแผนที่ + สั่งงานด้วยภาษาพูด (เห็น AI 3 ขั้น) → คนขับยืนยัน QR รับของ → ส่งโรงงาน → คู่ค้ายืนยันยอด → ผู้ดูแลเห็นรายรับ
