# W1 · A-ui — frontend กลางทั้งระบบ

เครื่อง A เลน A-ui รอบ W1
อ่าน steering ทั้งหมด และ docs/starter-prompt.md ข้อ 1, 8 (ส่วนหน้าตาและธีม) และ 14 ก่อน
backend ยังไม่มีใน worktree นี้ (เลน A-core ทำอยู่) เขียนตาม API ใน contract.md ทุกตัว
สร้างให้ครบ (เป็นเจ้าของ frontend/** ทั้งหมดในรอบนี้):
1. lib/api.ts, auth.tsx, hooks.ts (useLoad, useLive ใช้ EventSource ตัวเดียวต่อแท็บ), format.ts, types.ts ตาม Frontend API ใน contract
   และไฟล์ว่าง lib/types/A-core.ts A-ui.ts A-ai.ts A-flow.ts B-route.ts B-dash.ts B-drop.ts B-admin.ts (มีแค่ `export {}`)
2. components: ui.tsx (Button, Card, Badge, AiBadge, DateTabs, Loading, Empty, ErrorBox, Stat), Shell.tsx (สมาชิก/คนขับ/คู่ค้าธีมสว่างเมนูล่าง, ผู้ดูแลธีมเข้มแถบข้าง),
   MapView.tsx (Leaflet OSM ตาม props ใน contract), icons.tsx, NotificationBell.tsx (GET /api/notifications + useLive notify)
3. Login.tsx (ปุ่มเข้าใช้งานด่วนทุกบทบาท + ?as=) และ App.tsx ลงทะเบียนทุกเส้นทางในรายการหน้าเว็บของ contract ชี้ไปไฟล์หน้าของตัวเอง
   สร้างไฟล์หน้าว่างครบทุกไฟล์ในรายการ: element นอกสุด data-testid="page-<ชื่อหน้า>" + ข้อความ "กำลังสร้าง" + ใช้ Shell ของบทบาท
   หลังรอบนี้ห้ามใครแก้ App.tsx จึงต้องครบทุกเส้นทางตั้งแต่ตอนนี้
4. tests/smoke_pages.mjs ใช้ puppeteer-core กับ Chrome ในเครื่อง (หา path จาก env CHROME_PATH หรือที่ติดตั้งมาตรฐานของ Windows) และ BASE จาก tests/lib.mjs
   (ถ้ายังไม่มี lib.mjs ใน worktree นี้ ให้ใช้ BASE จาก env หรือ APP_PORT ใน .env แบบเดียวกัน แล้วเปลี่ยนไปใช้ lib.mjs ในรอบหน้า)
   เปิดทุกเส้นทางด้วย ?as= ของบทบาทนั้น ตรวจ data-testid ของหน้าและไม่มี JS error เท่านั้น ห้ามตรวจข้อความ
ผ่านเมื่อ: `docker compose up -d --build` ผ่าน (frontend build ไม่มี error ของ TypeScript) และเปิด /login ที่พอร์ตของเลนได้
smoke test เต็มรอรวมงานกับ A-core (ยังไม่มี login จริง) จบแล้วทำรายการ /check
