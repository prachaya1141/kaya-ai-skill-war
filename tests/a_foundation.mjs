// ทดสอบฐานระบบ W1: login ทุกบทบาท, meta 7 วัน, notifications, ?as= (quick login), เกณฑ์ 1 วินาที (ไม่รวม reset)
import { BASE, call, login, ok, done } from "./lib.mjs";

console.log("BASE =", BASE);

const v = await call(null, "GET", "/api/version");
ok(v.status === 200 && v.json.version, "GET /api/version");
ok(v.ms < 1000, `version ตอบเร็ว (${v.ms} ms)`);

const roles = { admin: "admin", driver1: "driver", driver2: "driver", member01: "member", company1: "member", partner1: "partner", partner4: "partner" };
const tokens = {};
for (const [u, role] of Object.entries(roles)) {
  const t = await login(u);
  tokens[u] = t;
  const me = await call(t, "GET", "/api/me");
  ok(me.status === 200 && me.json.role === role && !("pw_hash" in me.json), `login ${u} เป็น ${role}`);
  ok(me.ms < 1000, `/api/me ของ ${u} < 1 วินาที (${me.ms} ms)`);
}
const bad = await call(null, "POST", "/api/login", { username: "admin", password: "x" });
ok(bad.status === 401 && typeof bad.json.detail === "string", "รหัสผ่านผิด 401 มี detail ภาษาไทย");
ok((await call(null, "GET", "/api/me")).status === 401, "ไม่มีโทเคน 401");

const q = await call(null, "POST", "/api/login/quick", { username: "member05" });
ok(q.status === 200 && q.json.user.username === "member05", "login/quick (?as=) ได้โทเคน");
ok((await call(q.json.token, "GET", "/api/me")).json.username === "member05", "โทเคนจาก quick ใช้ได้");
ok((await call(null, "POST", "/api/login/quick", { username: "nobody" })).status === 404, "quick บัญชีที่ไม่มี 404");

const m = await call(null, "GET", "/api/meta");
ok(m.status === 200, "GET /api/meta");
ok(m.json.dates.length === 7, "meta.dates มี 7 วัน");
ok(m.json.dates[0].date === m.json.today, "วันแรก = วันนี้");
ok(m.json.dates[0].label.startsWith("วันนี้") && m.json.dates[1].label.startsWith("พรุ่งนี้"), "ป้ายวันนี้/พรุ่งนี้");
ok(m.json.windows.length === 4, "meta.windows 4 ช่วง");
ok(m.json.materials.length === 9, "meta.materials 9 วัสดุ");
ok(m.json.partners.length === 5 && m.json.depot && m.json.criteria && Array.isArray(m.json.pay_methods) && "ai_mode" in m.json, "meta มี partners depot criteria pay_methods ai_mode");
ok(m.ms < 1000, `meta < 1 วินาที (${m.ms} ms)`);

const n = await call(tokens.driver1, "GET", "/api/notifications");
ok(n.status === 200 && Array.isArray(n.json.items) && typeof n.json.unread === "number", "GET /api/notifications");
const r = await call(tokens.driver1, "POST", "/api/notifications/read", { all: true });
ok(r.status === 200 && r.json.unread === 0, "อ่านทั้งหมดแล้ว unread = 0");

ok((await call(tokens.member01, "POST", "/api/admin/reset")).status === 403, "สมาชิกเรียก reset ไม่ได้ (403)");
const ev = await fetch(`${BASE}/api/events?token=${tokens.member01}`);
ok(ev.status === 200 && (ev.headers.get("content-type") || "").includes("text/event-stream"), "SSE /api/events เชื่อมต่อได้");
await ev.body.cancel();

const reset = await call(tokens.admin, "POST", "/api/admin/reset");
ok(reset.status === 200 && reset.json.ok, `POST /api/admin/reset (${reset.ms} ms ไม่ใช้เกณฑ์ 1 วินาที)`);
const v2 = await call(null, "GET", "/api/version");
ok(v2.json.data_version > v.json.data_version, "reset เพิ่ม data_version");
ok((await call(tokens.admin, "GET", "/api/me")).status === 200, "โทเคนเดิมยังใช้ได้หลัง reset");

done();
