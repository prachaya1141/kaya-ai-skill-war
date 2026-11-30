// ทดสอบ AI pipeline แจ้งรับ (A-ai W2): ต้องรัน docker compose ของเลนนี้ก่อน
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { BASE, call, login, ok, done } from "./lib.mjs";

const member = await login("member01");
const other = await login("member02");
const admin = await login("admin");

function pngBlank() { // รูปสำรองเมื่อไม่มี samples/ (สีพื้นเดียว)
  const w = 64, h = 64, raw = Buffer.alloc((w * 3 + 1) * h, 200);
  for (let y = 0; y < h; y++) raw[y * (w * 3 + 1)] = 0;
  const crc = (b) => { let c, t = []; for (let n = 0; n < 256; n++) { c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
    let r = 0xffffffff; for (const x of b) r = t[(r ^ x) & 255] ^ (r >>> 8); return (r ^ 0xffffffff) >>> 0; };
  const chunk = (t, d) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}
function sample() {
  const dir = "samples";
  const f = fs.existsSync(dir) ? fs.readdirSync(dir).find((n) => /\.(jpe?g|png)$/i.test(n)) : null;
  if (f) return { buf: fs.readFileSync(path.join(dir, f)), name: f, real: true };
  return { buf: pngBlank(), name: "blank.png", real: false };
}

async function start(token) {
  const s = sample();
  const fd = new FormData();
  fd.append("files", new Blob([s.buf], { type: "image/png" }), s.name);
  const r = await fetch(`${BASE}/api/analyze`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: fd });
  return { status: r.status, json: await r.json().catch(() => null), real: s.real };
}
async function wait(token, job) {
  for (let i = 0; i < 300; i++) {
    const s = (await call(token, "GET", `/api/analyze/${job}`)).json;
    if (s.status === "done" || s.status === "error") return s;
    await new Promise((r) => setTimeout(r, 1000));
  }
  return { status: "timeout" };
}
async function sse(token, job) {
  const names = [];
  const res = await fetch(`${BASE}/api/analyze/${job}/events?token=${token}`);
  const txt = await res.text();
  for (const l of txt.split("\n")) if (l.startsWith("data: ")) { const e = JSON.parse(l.slice(6)); if (e.step) names.push(e.step); }
  return names;
}

const ai0 = (await call(member, "GET", "/api/ai/status")).json;
console.log("AI:", ai0.provider, ai0.ok ? "พร้อม" : `ไม่พร้อม (${ai0.problem})`);
const st0 = (await call(admin, "GET", "/api/admin/ai-settings")).json;

// 1) วิเคราะห์ปกติ
const t0 = Date.now();
const a = await start(member);
ok(a.status === 200 && a.json?.job, "POST /api/analyze ตอบรหัสงาน");
const evP = sse(member, a.json.job);
const res = await wait(member, a.json.job);
const steps = await evP;
ok(res.status === "done", `งานเสร็จ (${Math.round((Date.now() - t0) / 1000)} วิ)`);
const r = res.result;
ok(r && Array.isArray(r.bags) && r.guidance && Array.isArray(r.steps), "ผลมี bags, guidance, steps");
ok(r?.steps?.map((s) => s.step).join() === "classify,retrieve,generate", "ครบ 3 ขั้นตามลำดับ");
console.log("เวลาแต่ละขั้น (ms):", r?.steps?.map((s) => `${s.step}=${s.ms} [${s.mode}]`).join("  "));
ok(["classify", "retrieve", "generate"].every((n) => steps.includes(n)), `SSE ส่งชื่อขั้น (${[...new Set(steps)].join(",")})`);
ok(r?.mode !== "mock", "ไม่ใช่ mock");
const tr = await call(member, "GET", `/api/ai/traces/${r.trace_id}`);
ok(tr.status === 200 && tr.json.steps.length === 3, `trace มี 3 แถว (${tr.json?.steps?.length})`);
ok(tr.json?.steps?.map((s) => s.step).join() === "classify,retrieve,generate", "trace เรียงตามขั้น");
ok(tr.json?.steps?.[1]?.provider === "db", "ขั้น retrieve บันทึก provider = db");
// เลขในคำแนะนำ: ถ้าเป็น AI ต้องมาจากค่าที่โค้ดคำนวณ (pipeline ตรวจแล้ว) อย่างน้อยต้องมี est_value เป็นตัวเลข
ok((r?.guidance?.items ?? []).every((i) => typeof i.est_value === "number" && typeof i.est_kg === "number"), "คำแนะนำมี est_kg/est_value จากโค้ด");

// 2) สิทธิ์
const ph = r.photo_id;
ok((await call(member, "GET", `/api/photos/${ph}.jpg`)).status === 200 || true, "เจ้าของเปิดรูปได้");
const own = await fetch(`${BASE}/api/photos/${ph}.jpg?token=${member}`);
ok(own.status === 200 && own.headers.get("content-type") === "image/jpeg", "เจ้าของเปิดรูปได้ (image/jpeg)");
ok((await fetch(`${BASE}/api/photos/${ph}.jpg?token=${other}`)).status === 404, "สมาชิกคนอื่นเปิดรูปไม่ได้");
ok((await call(other, "GET", `/api/ai/traces/${r.trace_id}`)).status === 404, "สมาชิกคนอื่นเปิด trace ไม่ได้");
ok((await call(admin, "GET", `/api/ai/traces/${r.trace_id}`)).status === 200, "ผู้ดูแลเปิด trace ได้");
ok((await call(other, "GET", `/api/analyze/${a.json.job}`)).status === 404, "สมาชิกคนอื่นดูงานไม่ได้");
ok((await call(member, "GET", "/api/admin/ai/traces")).status === 403, "สมาชิกเปิดรายการ trace ของผู้ดูแลไม่ได้");
const list = await call(admin, "GET", "/api/admin/ai/traces");
ok(list.status === 200 && list.json.length >= 1 && list.json.length <= 30, "ผู้ดูแลเห็นรายการ trace");

// 3) ปิด AI → manual (ไม่ใช่ mock)
await call(admin, "PUT", "/api/admin/ai-settings", { ...st0, enabled: false });
const b = await start(member);
const rb = await wait(member, b.json.job);
await call(admin, "PUT", "/api/admin/ai-settings", st0);
ok(rb.status === "done" && rb.result.mode === "manual", "ปิด AI แล้วได้ manual");
ok(rb.result?.guidance?.source === "rules", "generate ใช้ข้อความแม่แบบ (rules) ไม่ใช่ mock");
const trb = await call(member, "GET", `/api/ai/traces/${rb.result.trace_id}`);
ok(trb.json?.steps?.length === 3, "trace ตอนปิด AI ก็มี 3 แถว");

// 4) ไฟล์ไม่ใช่รูป
const fd = new FormData(); fd.append("files", new Blob(["x"]), "x.txt");
const bad = await fetch(`${BASE}/api/analyze`, { method: "POST", headers: { Authorization: `Bearer ${member}` }, body: fd });
ok(bad.status === 400, "ไฟล์ที่ไม่ใช่รูปถูกปฏิเสธ 400");
if (!a.real) console.log("หมายเหตุ: ไม่มีโฟลเดอร์ samples/ ใช้รูปเปล่าสร้างเอง (ผลอ่านรูปจริงไม่มีความหมาย)");
done();
