---
inclusion: always
---
# สัญญากลาง (ห้ามเปลี่ยนชื่อหรือรูปแบบ ถ้าจำเป็นต้องเปลี่ยนให้เขียนใน docs/handoff.md)

## ตาราง (A-core สร้างครบทุกตารางใน W1)
users(id, username, pw_hash, role, display_name, member_type, phone, address, lat, lng, vehicle_id, partner_id, points, is_demo)
sessions(token_hash, user_id, created_at) · kv(key, value)   -- kv: criteria, ai_settings, data_version, ai_eval
materials(code, name_th, price_per_kg, kg_per_piece, accepted, factory, color, sort)
vehicles(id, name, plate, capacity_units, color, active, driver_user_id, inactive_reason)
partners(id, kind factory|shop, name, contact, phone, email, address, lat, lng, materials JSON)
partner_prices(id, partner_id, material, date, price, source)
photos(id, user_id, created_at, thumb, image, ai_json, ai_mode, ai_error, request_id)
requests(id, user_id, created_at, date, lat, lng, address, window_id, window_start, window_end, status, code6, units, est_kg, est_value,
         actual_kg, points, flags JSON, vehicle_id, eta_min, seq, confirmed_at, confirm_dist_m, picked_at, delivered_at,
         driver_ack_vehicle, allow_training, note, is_demo)
bags(id, request_id, letter, label, name, photo_id, box JSON, container_type, size, mixed, count_mode, visibility,
     ai_items JSON, items JSON, est_kg, accepted, found, mismatch, actual_kg)
plans(id, created_at, date, reason, plan JSON) · commands(id, created_at, user_id, text, parsed, mode, reply)
ai_calls(id, created_at, provider, model, task, duration_ms, queue_ms, prompt_tokens, completion_tokens, ok, fallback, error, user_id, trace_id, step, summary)
notifications(id, user_id, kind, title, body, link, request_id, dropoff_id, created_at, read_at)
dropoffs(id, date, vehicle_id, partner_id, status, code6, created_at, confirmed_at, confirm_dist_m, received_at, load_kg, is_demo,
         weighed_kg, amount, pay_method, pay_ref, partner_ack_at, flags JSON, note)
dropoff_items(id, dropoff_id, material, load_kg, weighed_kg, price_per_kg, amount) · dropoff_requests(dropoff_id, request_id)
training_samples(id, photo_id, request_id, user_id, created_at, ai_mode, ai_model, ai_json, label_json, edited, verified, approved, used_count)
pickup_checks(id, request_id, user_id, created_at, photos JSON, ai_mode, ai_model, ai_json, verdict, decided, agreed)   -- ใช้ใน W3 (A-core สร้างตารางตั้งแต่ W1)

## ค่าคงที่
วัสดุ: PET, HDPE, OTHER_PL, CARDBOARD, PAPER, ALU, STEEL, GLASS, REJECT
ช่วงนัด W1 09–11, W2 11–13, W3 13–15, W4 15–17 · กะ 08:00–18:00 · ถุง S=1 M=2 L=4 หน่วย · รถคันละ 40 หน่วย
สถานะคำขอ: pending → confirmed → picked → delivered · สถานะใบส่งของ: open → arrived → received (cancelled)
QR สมาชิก `YK1:<request_id>:<code6>` · QR ใบส่งของ `YKD1:<dropoff_id>:<code6>` · code6 ไม่มี 0 O 1 I
เงิน: ปัดครึ่งขึ้น 2 ตำแหน่ง math.floor(x*100+0.5)/100 · แต้ม = น้ำหนักจริง × 10
CO2E_PER_KG (กก. CO₂e ที่เลี่ยงได้ต่อ กก. รายวัสดุ) อยู่ใน sample_config ตั้งแต่ A1 เขียนกำกับว่า "ค่าตัวอย่าง ประมาณการ ไม่ใช่คาร์บอนเครดิต"

## ฟังก์ชันข้ามเครื่อง (A-core สร้างเป็น stub ใน W1 เจ้าของเติมของจริงในรอบที่ระบุ)
services/notify.py   push(user_ids, kind, title, body, link=None, request_id=None, dropoff_id=None) · admins() · drivers_of(vehicle_id) · partner_users(partner_id)   [W1 A-core ของจริง]
services/dispatch.py replan(reason, d=None, notify_drivers=True) -> plan | None · latest_plan(d)                                                  [stub W1 → จริง W2 B-route]
services/dropoff.py  sync(vehicle_id, d) -> None                                                                                                   [stub W1 → จริง W2 B-drop]
services/demo_today.py finish_today(plan) -> None  (seed.reset เรียกหลังจัดเส้นทางวันนี้ จำลองสถานะ "ระหว่างวัน")   [stub W1 → จริง W3 B-route]
ai/training.py       collect_from_request(request_id) · mark_verified(request_id)                                                                  [stub W1 → จริง W3 A-ai]
ai/provider.py       call(task, model_cls, system, user_text, image=None, user_id=None, examples=(), system_extra="") -> {ok, provider, model, parsed, error}  [W1 A-ai]
ai/jobs.py           start(kind, fn, *args, user_id) -> job_id · get(job_id) -> {status, progress, result, error} · sse(job_id) (StreamingResponse)  [W1 A-ai]
ai/vision.py         analyze_photo(photo_id, user_id) -> {mode, model, bags:[{letter, label, box, container_type, size, items:[{material, count}], est_kg}], notes[]}  [W1 A-ai]
ai/pipeline.py       run_intake(photo_id, user_id) -> {trace_id, mode, bags[], guidance:{text, items:[{material, advice, accepted, factory, est_value}]}, steps:[{step: "classify"|"retrieve"|"generate", model, ms, summary}]}  [W2 A-ai]
ai/command.py        run_command(text, d, user_id) -> {trace_id, action, vehicle_id, reason, explanation, mode, steps[]}   (เสนอเท่านั้น ผู้ดูแลยืนยันเอง)              [W3 B-dash]
services/knowledge.py search(text, materials=(), k=4) -> [{id, title, text, source}] · material_context(materials) -> {material: {name_th, price_per_kg, accepted, factory, partner, rule}}  [stub W1 A-core → จริง W2 B-admin]
services/photos.py   save_upload(user_id, bytes) -> photo_id (ย่อรูป + thumb)                                                                     [W2 A-ai]
ai/settings.py       get() -> {enabled, local, cloud, collect, auto_approve, hints, fewshot}                                                       [W1 A-ai]


## Core API (A-core สร้างใน W1 · เลนอื่นเขียนโค้ดเรียกตามนี้ได้ทันที แม้ของจริงยังไม่รวมเข้ามา)
app/core/config.py   env(key, default="") -> str (อ่าน .env สดตาม mtime) · ai_provider() -> "ollama"|"claude"|"mock"|""
app/core/db.py       LOCK (RLock) · q(sql, args=()) -> list[dict] · one(sql, args=()) -> dict|None · run(sql, args=()) -> lastrowid
                     tx() context manager (BEGIN IMMEDIATE ภายใต้ LOCK) · kv_get(key, default=None) / kv_set(key, value) (เก็บเป็น JSON)
app/core/events.py   publish(event, data, user_ids=None)   (None = ส่งทุกคนที่เชื่อมต่อ, notify ส่งเฉพาะ user_ids)
app/core/errors.py   AppError(status, message_th)
app/core/clock.py    now() (Asia/Bangkok) · today() -> date · date_label(d) -> "วันนี้" | "พรุ่งนี้" | "ศ. 29 พ.ย."
app/core/security.py hash_pw(pw) · verify_pw(pw, h) · new_token() -> (token, token_hash)
app/core/bg.py       spawn(fn, *args) รันในเธรดเบื้องหลัง จับ exception แล้ว log ไม่ทำให้แอปล้ม
app/api/deps.py      Member · Driver · Admin · Partner · Anyone  (FastAPI dependency คืน user dict)

## Frontend API (A-ui สร้างใน W1)
lib/api.ts       api.get<T>(path) · api.post<T>(path, body?) · api.put<T>(path, body?) · api.upload<T>(path, FormData) · โยน ApiError{status, detail}
lib/auth.tsx     AuthProvider · useAuth() -> {user, login(username, pw), quick(username), logout()}
lib/hooks.ts     useLoad<T>(path|null, deps?) -> {data, error, loading, reload} · useLive(events: string[], handler) (EventSource ตัวเดียวต่อแท็บ)
lib/format.ts    baht(n) · kg(n) · dateTh(d) · windowLabel(id)
lib/types.ts     type กลาง (User, Meta, Material, Window, Notification) · type ของเลนอยู่ใน lib/types/<เลน>.ts เท่านั้น
components/ui.tsx      Button, Card, Badge, AiBadge{source: "ai"|"ai_local"|"mock"|"rules"|"manual"}, DateTabs, Loading, Empty, ErrorBox, Stat
components/MapView.tsx {center?, markers:[{id, lat, lng, color?, label?, popup?}], lines?:[{points:[[lat,lng]], color, dashed?}], focusId?, onPick?(lat, lng)}
components/Shell.tsx   <Shell role title>{children}</Shell>
components/QrConfirm.tsx (W2 โดย A-ui) {expectedPrefix: "YK1"|"YKD1", onSubmit(p: {code, lat, lng, simulated_position}): Promise<void>}
components/AiTrace.tsx (W2 โดย A-flow) {traceId?, steps?, live?} แสดงขั้น classify → retrieve → generate พร้อมโมเดล เวลา สรุป
pages/driver/NavPage.tsx (W2 โดย A-ui) export NavView ใช้ซ้ำได้ด้วย prop target {lat, lng, label}

## tests/lib.mjs (A-core สร้างใน W1)
BASE (env BASE หรือ http://localhost:<APP_PORT จาก .env ของ worktree> ค่าเริ่ม 8088) · login(username) -> token · call(token, method, path, body?) -> {status, json, ms}
ok(cond, msg) · done() (พิมพ์สรุปผ่าน/ไม่ผ่าน และ exit code 1 ถ้ามีข้อไม่ผ่าน)

## กติกาที่ทุกเลนต้องทำเหมือนกัน (จากผลซ้อม 27 พ.ย.)
- POST /api/requests ตอบทันทีหลังบันทึกคำขอ แล้วสั่งจัดเส้นทางเบื้องหลังด้วย bg.spawn (ส่ง SSE request_created ทันที และ plan_updated เมื่อจัดเสร็จ)
- kv data_version: POST /api/admin/reset เพิ่มค่านี้ทุกครั้ง dispatch.replan อ่านค่านี้ตอนเริ่ม ถ้าตอนจะบันทึกค่าเปลี่ยนแล้ว (มีการ reset ระหว่างคิด) ให้ทิ้งผล ไม่บันทึกแผน และไม่ส่งแจ้งเตือน
  การบันทึกแผนทำภายใต้ db.LOCK เดียวกับ reset
- ทุกหน้ามี element นอกสุดที่มี data-testid="page-<ชื่อหน้า>" (เช่น page-member-new, page-admin-dispatch) หน้าว่างของ W1 ก็ต้องมี
  smoke test ตรวจ testid นี้และ JS error เท่านั้น ห้ามตรวจข้อความบนหน้า (ข้อความเปลี่ยนเมื่อเลนอื่นเติมหน้า)
- เกณฑ์เวลาตอบ API 1 วินาทีในสคริปต์ทดสอบ ไม่ใช้กับ reset, replan, analyze (ออกแบบให้ใช้เวลาหลายวินาที)
- ห้ามสองเลนต่อท้ายไฟล์เดียวกัน (ผลซ้อม: git รวม types.ts ผิดโดยไม่เตือน build ล้ม) จึงแยก type, handoff, router, หน้า และ test เป็นไฟล์ต่อเจ้าของ

## แผนเส้นทาง (plans.plan JSON และ response ของ dashboard)
{date, routes:[{vehicle_id, name, color, stops:[{id, seq, eta, window_id, lat, lng, units, est_kg}], km, km_pickup, km_dropoff, start, end,
  dropoffs:[{partner_id, name, lat, lng, eta, kg, materials}]}], dropped:[{id, reason}], baseline_km, saved_pct, checks:{ok, problems[], notes[]}}

## SSE GET /api/events?token=
plan_updated{date} · request_created{id, date} · request_updated{id} · data_changed{what} · notify{id, kind, title, body, link} (ส่งเฉพาะผู้รับ)
ai_job{job, status, step?, progress, result?} (งานวิเคราะห์รูป ส่งชื่อขั้น classify/retrieve/generate ระหว่างทำ)

## router: 1 ไฟล์ต่อเจ้าของ (A-core สร้างครบทุกไฟล์เป็น router ว่างใน W1 และลงทะเบียนใน main.py แล้วห้ามใครแก้ main.py)
general.py     : POST /api/login, /api/login/quick, /api/logout · GET /api/me, /api/meta, /api/version, /api/events, /api/notifications · POST /api/notifications/read
admin.py       : POST /api/admin/reset (W1 A-core) · GET /api/admin/dashboard?date= · POST /api/admin/replan?date= · POST /api/admin/vehicles/{id} · POST /api/admin/command (เสนอเท่านั้น) · POST /api/admin/command/confirm
analyze.py     : POST /api/analyze · GET /api/analyze/{job} · GET /api/analyze/{job}/events · GET /api/ai/status · GET /api/photos/{id}.jpg
member.py      : POST /api/requests · GET /api/my/requests · GET /api/requests/{id} · GET /api/requests/{id}/qr.svg
driver.py      : GET /api/driver/route?date= · GET /api/driver/stops/{id} · POST /api/driver/stops/{id}/confirm|pickup|ack · POST /api/driver/ack?date=
driver_ai.py   : (ว่าง ไม่ทำในการแข่ง)
ai_admin.py    : GET|PUT /api/admin/ai-settings · GET /api/admin/training · POST /api/admin/training/{id} · GET /api/admin/ai/traces (ล่าสุด 30) · GET /api/ai/traces/{trace_id} (เจ้าของหรือผู้ดูแล)
dropoff.py     : GET /api/driver/dropoffs · GET /api/driver/dropoffs/{id} · POST /api/driver/dropoffs/{id}/confirm|receive · POST /api/driver/deliver
                 GET /api/partner/me · GET /api/partner/dropoffs/{id}/qr.svg · POST /api/partner/dropoffs/{id}/ack · GET /api/admin/finance?date=
admin_ops.py   : (ว่าง สำรองให้โจทย์เพิ่มหน้างาน)
prices.py      : (ว่าง สำรองให้โจทย์เพิ่มหน้างาน)
admin_demo.py  : POST /api/admin/demo/prepare
admin_impact.py: (ว่าง สำรองให้โจทย์เพิ่มหน้างาน)
GET /api/meta = {materials[], windows[], dates[{date, label, date_th, past_windows[]}], today, depot, partners[], criteria, pay_methods[], ai_mode}
เจ้าของของแต่ละไฟล์ในแต่ละรอบดูใน docs/lanes/W<n>/README.md

## หน้าเว็บ: 1 ไฟล์ต่อเส้นทาง (A-ui ลงทะเบียนครบใน App.tsx ใน W1 ชี้ไปไฟล์หน้าว่างที่มี data-testid แล้วห้ามใครแก้ App.tsx)
/login Login.tsx · /member member/Home.tsx · /member/new member/New.tsx · /member/requests/:id member/RequestDetail.tsx
/driver driver/RoutePage.tsx · /driver/stop/:id driver/StopPage.tsx · /driver/nav/:id driver/NavPage.tsx · /admin/training admin/Training.tsx
/driver/deliver driver/DeliverPage.tsx · /driver/drop/:id driver/DropoffPage.tsx · /driver/nav-drop/:id driver/NavDropPage.tsx · /partner partner/Home.tsx
/admin admin/Overview.tsx · /admin/dispatch admin/Dispatch.tsx · /admin/log admin/Log.tsx · /admin/partners admin/Partners.tsx · /admin/settings admin/Settings.tsx
/prices Prices.tsx · /admin/demo admin/Demo.tsx · /admin/impact admin/Impact.tsx
ทุกหน้ารับ `?as=<username>` เพื่อเข้าบัญชีตัวอย่างทันที (โทเคนเก็บใน sessionStorage)
