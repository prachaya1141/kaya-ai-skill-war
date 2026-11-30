# W1 (10:10–10:50) — ใครเป็นเจ้าของไฟล์ไหน

แต่ละเลนแก้ได้เฉพาะไฟล์ในแถวของตัวเอง (รวมไฟล์ใหม่ในแถวนั้น) ไฟล์ที่ไม่อยู่ในตารางนี้ห้ามแตะในรอบนี้

| เลน | ไฟล์ |
|---|---|
| A-core | app/core/*, app/api/deps.py, app/domain/*, app/schemas/*, app/main.py, app/api/routers/*.py (ทุกไฟล์ใน contract: general.py และ admin.py มีของจริง ไฟล์อื่นเป็น router ว่าง), app/services/__init__.py, notify.py, seed.py, catalog.py, dispatch.py (stub), dropoff.py (stub), demo_today.py (stub), knowledge.py (stub), Dockerfile, docker-compose.yml, requirements.txt, .env.example, tests/lib.mjs, tests/a_foundation.mjs |
| A-ui | frontend/** ทั้งหมด (lib/*, lib/types.ts, lib/types/<ทุกเลน>.ts เป็นไฟล์ว่าง, components กลาง, App.tsx, หน้าว่างทุกหน้าใน contract), tests/smoke_pages.mjs, tests/package.json |
| A-ai | app/ai/__init__.py, provider.py, settings.py, vision.py, jobs.py, training.py (stub), tests/a_ai_check.py |
| A-flow | app/services/pickup_request.py (เฉพาะฟังก์ชันคำนวณ), tests/a_request_check.py, tests/a_member.mjs, tests/a_driver.mjs |
| B-route | app/services/planner.py, tests/b_planner_check.py |
| B-dash | app/ai/command.py, app/services/dashboard.py, tests/b_dash_check.py |
| B-drop | app/services/loads.py, tests/b_loads_check.py |
| B-admin | app/knowledge/** (ข้อมูลอ้างอิงสำหรับขั้น retrieve), tests/b_dispatch.mjs, tests/b_dropoff.mjs |
| HUB | docs/handoff/*, docs/extra-requirement.md, scripts/*, .kiro/* (คนเท่านั้น) |

ลำดับเวลา: เครื่อง B เริ่มได้ทันทีหลังได้ repo (ไม่พึ่งโครงเครื่องมือ) · เครื่อง A เริ่มหลัง HUB commit โครงเครื่องมือ (W0)
รวมงานรอบนี้: 10:50–10:57 · รอบนี้สั้น (40 นาที) ทำเฉพาะข้อในไฟล์ ห้ามขยายงาน
