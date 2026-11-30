# W0 · HUB เครื่อง A — โครงเครื่องมือ (10:00–10:10)

HUB เครื่อง A รอบ W0: สร้างโครงเครื่องมือให้ทุกเลนใช้ร่วมกัน ยังไม่มีเลนอื่นทำงาน ห้ามเขียนตรรกะของระบบ
อ่าน steering ทั้งหมด (โดยเฉพาะ tech.md และ structure.md) ก่อน แล้วสร้าง:
1. Dockerfile 2 ขั้น: node:20-alpine build `frontend/` เป็น `frontend/dist` → python:3.12-slim ติดตั้ง requirements.txt คัดลอก app/ และ dist แล้วรัน uvicorn app.main:app --host 0.0.0.0 --port 8000
2. docker-compose.yml ตาม tech.md: service app พอร์ต "${APP_PORT:-8088}:8000" (ห้ามมี container_name), volume ./app ./data ./.env:ro, uvicorn --reload,
   extra_hosts host.docker.internal:host-gateway, profile dev รัน Vite พอร์ต "${VITE_PORT:-5173}:5173"
3. .env.example (ทุกตัวแปรใน tech.md ไม่มีค่า key) และ requirements.txt ตรึงเวอร์ชัน (fastapi, uvicorn[standard], pydantic, httpx, pillow, qrcode, ortools==9.11.4210, anthropic, python-multipart)
4. frontend: package.json (react 19, react-dom, react-router-dom, leaflet, @types/leaflet, jsqr, vite, @vitejs/plugin-react, typescript, tailwindcss 3, postcss, autoprefixer),
   vite.config.ts (พอร์ตจาก VITE_PORT, proxy /api ไป http://app:8000), tsconfig.json, tailwind.config.js, postcss.config.js, index.html (ฟอนต์ IBM Plex Sans Thai),
   src/main.tsx, src/index.css, src/App.tsx (หน้าเดียวเขียนว่า Khaya มี data-testid="page-root")
   สร้าง package-lock.json ด้วย `docker run --rm -v "${PWD}/frontend:/w" -w /w node:20-alpine npm install`
5. tests/package.json (type module, dependency puppeteer-core เท่านั้น ใช้ Chrome ที่ติดตั้งในเครื่อง)
6. app/__init__.py, app/api/__init__.py, app/api/routers/__init__.py, app/main.py ขั้นต่ำ: GET /api/version คืน {"version": "0.0.1"} และเสิร์ฟ frontend/dist เป็น SPA
ผ่านเมื่อ: `docker compose up -d --build` สำเร็จ, http://localhost:8088/api/version ตอบ และ http://localhost:8088 เห็นคำว่า Khaya
จบแล้ว `git add -A` และ commit ข้อความ "[HUB] โครงเครื่องมือ" (ห้าม push คนจะ push เอง)
