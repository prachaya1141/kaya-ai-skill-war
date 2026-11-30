# คำขอจากเลน A-core

เลน A-core เขียนต่อท้ายไฟล์นี้เท่านั้น (เลนอื่นห้ามแก้) รูปแบบ:
## ถึง <เลน> — <W?> — <เรื่อง>
อาการ / สิ่งที่ต้องการ, วิธีทำซ้ำ, ไฟล์ที่เกี่ยวข้อง


## ถึง A-ui — W1 — รูปแบบ response ของ general.py
- POST /api/login, /api/login/quick (body `{username}`) → `{token, user}` · GET /api/me → user (ไม่มี pw_hash)
- user = {id, username, role, display_name, member_type, phone, address, lat, lng, vehicle_id, partner_id, points, is_demo}
- GET /api/notifications → `{items: [{id, kind, title, body, link, request_id, dropoff_id, created_at, read_at}], unread}`
- POST /api/notifications/read body `{ids?: number[], all?: boolean, request_id?: number}` → `{ok, unread}`
- GET /api/version → `{version, data_version}` · SSE ใช้ `?token=` ส่ง event ชื่อตาม contract (มี event `hello` ตอนเชื่อมต่อ)
- meta.dates[].label เช่น "วันนี้ 30 พ.ย. 2569" · date_th "30 พ.ย. 2569" (พ.ศ.)
