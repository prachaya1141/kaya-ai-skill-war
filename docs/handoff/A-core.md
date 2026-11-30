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


## ถึง HUB — W3 — ตอบ 500 เป็นข้อความไทย (แก้ app/main.py)
ตอนนี้ error ที่ไม่คาดคิดตอบ text/plain "Internal Server Error" (main.py มีแค่ handler ของ AppError และ validation) เลน A-core แก้ main.py ไม่ได้
เพิ่มต่อจาก validation_error:
```python
@app.exception_handler(Exception)
async def unexpected(_: Request, e: Exception):
    logging.getLogger("khaya").exception("unhandled: %s", e)
    return JSONResponse({"detail": "ระบบขัดข้องชั่วคราว กรุณาลองใหม่อีกครั้ง หากยังไม่หายแจ้งผู้ดูแล"}, status_code=500)
```

## ถึง A-ui — W3 — หน้าเว็บไม่ค้างเมื่อ API ช้า
frontend/src/lib/api.ts เรียก fetch ไม่มี timeout (บรรทัด ~17) ถ้า API ค้างหน้าจะหมุนไม่จบ ขอใส่ AbortController ราว 30 วินาที (reset/analyze ให้ยาวกว่า) แล้วโยน ApiError(0, "เซิร์ฟเวอร์ตอบช้า กรุณาลองใหม่")
SSE ใช้ EventSource ต่อใหม่เองเมื่อหลุดอยู่แล้ว (ตรวจแล้ว ไม่ต้องแก้)

## ถึง A-flow — W3 — tests/a_driver.mjs พังสุ่ม (ซ้ำกับคำขอของ HUB)
รันบน worktree นี้แล้ว "จุด B อยู่ในเส้นทางของคนขับ" ไม่ผ่าน เพราะ planner จัดคำขอ B ให้รถอีกคัน ยังไม่ได้แก้ในโค้ดที่เห็น ไม่ใช่บั๊กของระบบ
