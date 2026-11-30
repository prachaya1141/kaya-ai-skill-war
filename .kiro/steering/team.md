---
inclusion: always
---
# ทีม 2 เครื่อง × หลายเลน (1 แชต Kiro = 1 เลน = 1 git worktree = 1 branch)

ดูว่าคุณคือเลนไหนจาก LANE.md ที่รากของโฟลเดอร์ (lanes.ps1 สร้างให้ ไม่อยู่ใน git) และจากบรรทัดแรกของ prompt
ถ้าไม่มี LANE.md แปลว่าคุณอยู่ใน hub (โฟลเดอร์หลัก branch main) หน้าที่ของ hub คือแก้ conflict ตอนรวมงานและแก้บั๊กที่คนสั่ง ไม่เขียนฟีเจอร์ใหม่

| เลน | เครื่อง | ดูแลอะไร (ไฟล์จริงของแต่ละรอบอยู่ใน docs/lanes/W<n>/README.md) |
|---|---|---|
| A-core | A | backend กลาง: core, db, seed, notify, คนขับฝั่งรับของ, สคริปต์เดโมครบเส้นทาง |
| A-ui | A | frontend กลาง: lib, components กลาง, App.tsx, QrConfirm, NavPage, หน้าคนขับ |
| A-ai | A | app/ai/* (ยกเว้น command.py): provider, vision, jobs, AI pipeline ตอนแจ้งรับ, สอน AI ด้วยตัวอย่าง |
| A-flow | A | สมาชิก: สร้างคำขอ, หน้าสมาชิก, AiTrace, หน้า AI ของผู้ดูแล |
| B-route | B | planner, dispatch, ข้อมูลสาธิต "ระหว่างวัน", ปุ่มเตรียมเดโม, วิดีโอสำรอง |
| B-dash | B | แดชบอร์ดจัดรถ, AI pipeline คำสั่งผู้จัดรถ, ภาพรวมผู้ดูแล, FinanceCard, สคริปต์พิตช์ |
| B-drop | B | ของบนรถ, ส่งโรงงาน, รับเงิน, หน้าคนขับฝั่งส่งของ, พอร์ทัลคู่ค้า |
| B-admin | B | ข้อมูลอ้างอิง + knowledge.py (ขั้น retrieve), โจทย์เพิ่มหน้างาน, README |

## กติกา
1. แก้ได้เฉพาะไฟล์ที่ตารางของรอบนี้ (docs/lanes/W<n>/README.md) ให้เลนของคุณ และไฟล์ใหม่ที่ตารางนั้นระบุ
   ไฟล์ของเลนอื่นห้ามแตะ แม้เห็นว่าผิด ให้เขียนคำขอต่อท้าย docs/handoff/<เลนของคุณ>.md หัวข้อ `## ถึง <เลน> — <เรื่อง>` แล้วทำงานส่วนอื่นต่อ
   ทุกรอบ ทุกเลนเป็นเจ้าของ frontend/src/lib/types/<เลน>.ts และ docs/handoff/<เลน>.md ของตัวเองเสมอ (ไม่ต้องอยู่ในตาราง)
2. app/main.py และ frontend/src/App.tsx ลงทะเบียน router และหน้าครบตั้งแต่ W1 ห้ามแก้ ถ้าจำเป็นต้องมีเส้นทางใหม่ ให้ขอผ่าน handoff
3. ห้ามเพิ่มไลบรารี (requirements.txt, frontend/package.json, tests/package.json)
4. type ของหน้าเว็บใส่ frontend/src/lib/types/<เลน>.ts ของตัวเองเท่านั้น ห้ามต่อท้าย lib/types.ts
5. git: commit บ่อย ๆ บน branch ของเลน ข้อความ commit ขึ้นต้นด้วย `[<เลน>]`
   ห้าม push, pull, merge, rebase, checkout, switch, reset, stash, cherry-pick, worktree คนที่ hub เป็นคนรวมงาน
6. docker: รัน docker compose เฉพาะในโฟลเดอร์นี้ (พอร์ตของเลนอยู่ใน .env และ LANE.md)
   ห้าม docker compose down -v, docker system prune, docker rm/stop คอนเทนเนอร์ของโฟลเดอร์อื่น ห้ามแก้ APP_PORT VITE_PORT COMPOSE_PROJECT_NAME ใน .env
7. ห้ามอ่านหรือเขียนไฟล์นอกโฟลเดอร์นี้ (worktree ของเลนอื่นอยู่โฟลเดอร์ข้าง ๆ)
8. ระบบต้องรันได้ตลอด ถ้าส่วนของเลนอื่นยังไม่มีใน worktree นี้ (กำลังทำในรอบเดียวกัน) ให้เขียนเรียกตาม contract.md เรียกผ่าน stub และอย่าล้ม
   ทดสอบส่วนที่ทดสอบได้ แล้วบอกในรายงานว่าข้อไหน "รอรวมงาน"
9. อย่าเขียนงานของรอบอื่นหรือของเลนอื่นล่วงหน้า แม้จะว่าง ถ้าเสร็จเร็วให้ทดสอบเพิ่มและเก็บงานให้เรียบร้อย
10. จบรอบ: ทำ /check รายงานตามจริง แล้วพิมพ์บรรทัดสุดท้ายบรรทัดเดียว
    `LANE DONE <เลน> W<n>` หรือ `LANE BLOCKED <เลน> W<n>: <เหตุผล>`
11. ตอบภาษาไทยสั้น ๆ ไม่ต้องอธิบายโค้ดยาว
