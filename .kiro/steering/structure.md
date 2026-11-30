---
inclusion: always
---
# โครงสร้างโค้ด (ชั้นล่างไม่รู้จักชั้นบน)

app/main.py               lifespan (seed, อุ่น solver), รวม router ทุกไฟล์ (ลงทะเบียนครบตั้งแต่ W1), แปลง AppError เป็น {"detail": ...}, เสิร์ฟ SPA
app/api/routers/          บาง ๆ: ตรวจสิทธิ์แล้วเรียก service · 1 ไฟล์ต่อ 1 เจ้าของ (ดูรายการใน contract.md)
app/api/deps.py           Member / Driver / Admin / Partner / Anyone
app/schemas/              pydantic ของ request/response
app/services/             ตรรกะทั้งหมด ไม่รู้จัก HTTP โยน AppError(status, ข้อความไทย)
app/ai/                   provider (Ollama/Claude/mock + คิวทีละ 1), vision, command, jobs (งานวิเคราะห์ + SSE), settings, training, evaluate
app/core/                 config, db, security, events (SSE hub), clock, errors, bg (Core API ใน contract.md)
app/domain/               constants, sample_config (ค่าตัวอย่างทั้งหมด)
frontend/src/lib/         api.ts, auth.tsx, hooks.ts (useLoad, useLive ใช้ EventSource ตัวเดียวต่อแท็บ), types.ts (type กลาง), types/<เลน>.ts (type ของแต่ละเลน), format.ts
frontend/src/components/  ui.tsx, Shell.tsx, MapView.tsx, icons.tsx, NotificationBell.tsx, QrConfirm.tsx, FinanceCard.tsx, ImpactCard.tsx
frontend/src/pages/       1 ไฟล์ต่อ 1 เส้นทาง (รายการใน contract.md) ลงทะเบียนใน App.tsx ครบตั้งแต่ W1
tests/                    lib.mjs (ตัวช่วยกลาง), a_*.mjs, b_*.mjs, smoke_pages.mjs, *_check.py (ตรรกะบริสุทธิ์)
docs/lanes/W<n>/          งานของแต่ละเลนในรอบ n และ README.md = ตารางว่าไฟล์ไหนเป็นของเลนไหนในรอบนั้น
docs/handoff/<เลน>.md     คำขอที่เลนนั้นส่งถึงเลนอื่น (แต่ละเลนเขียนเฉพาะไฟล์ของตัวเอง จึงไม่ชนกันตอนรวมงาน)
scripts/                  lanes.ps1, pane.ps1, panes.ps1, merge.ps1, sync.ps1, status.ps1 (ของ hub ห้ามเลนแก้)
LANE.md                   ชื่อเลน รอบ branch พอร์ต ของ worktree นี้ (สร้างโดย lanes.ps1 ไม่อยู่ใน git)
