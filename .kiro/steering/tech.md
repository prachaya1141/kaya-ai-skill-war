---
inclusion: always
---
# เทคโนโลยี

- Backend: Python 3.12, FastAPI, uvicorn, pydantic v2, httpx, Pillow, qrcode, ortools, anthropic (ตรึงเวอร์ชันใน requirements.txt)
- SQLite ไฟล์เดียว WAL, เชื่อมต่อแยกต่อเธรด, RLock สำหรับคำสั่งเขียนสำคัญ, migrate เพิ่มคอลัมน์ด้วย ALTER TABLE
- Frontend: React 19 + TypeScript + Vite + Tailwind 3 + react-router, Leaflet (OSM), jsQR, ฟอนต์ IBM Plex Sans Thai
- Docker: Dockerfile 2 ขั้น (build หน้าเว็บ → image Python เสิร์ฟ API + SPA)
  docker-compose: service app พอร์ต "${APP_PORT:-8088}:8000", mount ./app (uvicorn --reload), ./data, ./.env:ro, extra_hosts host.docker.internal:host-gateway,
  profile dev รัน Vite พอร์ต "${VITE_PORT:-5173}:5173" proxy /api ไป app
  ห้ามตั้ง container_name ใน compose (แต่ละ worktree แยกกันด้วย COMPOSE_PROJECT_NAME ใน .env)
- .env อ่านสดตาม mtime: AI_PROVIDER (ว่าง=เลือกเอง: ollama → claude → โหมดกรอกเอง, ไม่ตกไป mock | ollama | claude | mock = เฉพาะสคริปต์ทดสอบ), ANTHROPIC_API_KEY, ANTHROPIC_MODEL=claude-sonnet-5-5,
  OLLAMA_URL=http://host.docker.internal:11434, OLLAMA_VISION_MODEL=gemma4:12b, QUICK_LOGIN=1
  และตัวแปรของ worktree: APP_PORT, VITE_PORT, COMPOSE_PROJECT_NAME (scripts/lanes.ps1 ตั้งให้ ห้ามแก้เอง)
- ทดสอบด้วยสคริปต์ Node (fetch) ใน tests/ ใช้ tests/lib.mjs หา BASE จากพอร์ตของ worktree ไม่ต้องเขียน unit test รายฟังก์ชัน
  ตรรกะบริสุทธิ์ (ไม่แตะฐานข้อมูล) ทดสอบด้วย tests/*_check.py รันในคอนเทนเนอร์ชั่วคราว:
  docker run --rm -v "${PWD}:/w" -w /w python:3.12-slim sh -c "pip install -q -r requirements.txt && python tests/<ไฟล์>_check.py"
- ใช้ไลบรารีเท่าที่ระบุ ห้ามเพิ่มไลบรารีใหม่ (requirements.txt และ package.json เป็นของ hub) เขียนให้ง่ายที่สุดที่ทำงานได้
- .gitattributes ตั้ง `* text=auto eol=lf` (เครื่องเป็น Windows สคริปต์ .sh ห้ามเป็น CRLF)
- ห้ามพิมพ์ค่า key ลง log หรือหน้าจอ ห้าม commit .env, data/ และ LANE.md
