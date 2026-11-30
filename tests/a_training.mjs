// ทดสอบสอน AI ด้วยตัวอย่าง (A-ai W3): แจ้งรับ (อนุญาตใช้รูป) → คนขับรับตรงทุกถุง → ตัวอย่างอนุมัติ → อ่านรูปครั้งถัดไปใช้ตัวอย่าง
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { BASE, call, login, ok, done } from "./lib.mjs";

const member = await login("member01");
const driver = await login("driver1");
const admin = await login("admin");

function pngBlank() {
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
  if (f) return { buf: fs.readFileSync(path.join(dir, f)), name: f };
  return { buf: pngBlank(), name: "blank.png" };
}
async function analyze(token) {
  const s = sample();
  const fd = new FormData();
  fd.append("files", new Blob([s.buf], { type: "image/png" }), s.name);
  const r = await fetch(`${BASE}/api/analyze`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: fd });
  const j = await r.json();
  for (let i = 0; i < 300; i++) {
    const st = (await call(token, "GET", `/api/analyze/${j.job}`)).json;
    if (st.status === "done" || st.status === "error") return { ...st, photo_ids: j.photo_ids };
    await new Promise((r) => setTimeout(r, 1000));
  }
  return { status: "timeout" };
}

const st0 = (await call(admin, "GET", "/api/admin/ai-settings")).json;
await call(admin, "PUT", "/api/admin/ai-settings", { ...st0, collect: true, auto_approve: true, hints: true, fewshot: 2 });
const status = (await call(member, "GET", "/api/ai/status")).json;
console.log("AI:", status.provider, status.model, status.ok ? "พร้อม" : `ไม่พร้อม (${status.problem})`);
ok(status.provider !== "mock" || process.env.ALLOW_MOCK, "ไม่ตกไปใช้ mock เอง");

// สิทธิ์
ok((await call(member, "GET", "/api/admin/training")).status === 403, "สมาชิกเปิดรายการตัวอย่างไม่ได้");
ok((await call(member, "POST", "/api/admin/training/1", { approved: true })).status === 403, "สมาชิกอนุมัติตัวอย่างไม่ได้");

// 1) อ่านรูป + แจ้งรับ (อนุญาตใช้รูป)
const r1 = await analyze(member);
ok(r1.status === "done", "อ่านรูปรอบแรกเสร็จ");
const bag = r1.result.bags[0];
const items = bag.items?.length ? bag.items.map((i) => ({ ...i })) : [{ material: "PET", count: 4 }];
const meta = (await call(member, "GET", "/api/meta")).json;
const today = meta.dates[0].date;
const win = meta.windows[meta.windows.length - 1].id;
const req = await call(member, "POST", "/api/requests", {
  pickup_date: today, window_id: win, lat: 13.8, lng: 100.55, address: "ทดสอบสอน AI", allow_training: true,
  photo_ids: r1.photo_ids, trace_id: r1.result.trace_id,
  bags: [{ letter: "A", size: bag.size || "S", photo_id: r1.photo_ids[0], box: bag.box ?? null,
           ai_items: r1.result.mode === "manual" ? null : bag.items, items }],
});
ok(req.status === 200 || req.status === 201, `แจ้งรับสำเร็จ (${req.status})`);
const rid = req.json.id;
await new Promise((r) => setTimeout(r, 4000));

let list = (await call(admin, "GET", "/api/admin/training")).json;
let s = list.items?.find((x) => x.request_id === rid);
ok(!!s, "เก็บตัวอย่างจากคำขอที่อนุญาตแล้ว");
ok(s && !s.verified && !s.approved, "ยังไม่ยืนยัน/ไม่อนุมัติก่อนคนขับตรวจ");
ok((await call(admin, "POST", `/api/admin/training/${s?.id}`, { approved: true })).status === 422, "อนุมัติก่อนยืนยันไม่ได้ (422)");

// 2) คนขับรับตรงทุกถุง
const code6 = (await call(member, "GET", `/api/requests/${rid}`)).json.code6;
const pos = { lat: 13.8, lng: 100.55, simulated_position: "at_pin" };
const cf = await call(driver, "POST", `/api/driver/stops/${rid}/confirm`, { code: `YK1:${rid}:${code6}`, ...pos });
ok(cf.status === 200, `คนขับยืนยันจุด (${cf.status})`);
const detail = (await call(driver, "GET", `/api/driver/stops/${rid}`)).json;
const bags = (detail.bags ?? []).map((b) => ({ id: b.id, found: true, mismatch: false, actual_kg: 1.2 }));
const pk = await call(driver, "POST", `/api/driver/stops/${rid}/pickup`, { bags, actual_kg: 1.2 * bags.length });
ok(pk.status === 200, `คนขับรับของตรงทุกถุง (${pk.status})`);

list = (await call(admin, "GET", "/api/admin/training")).json;
s = list.items?.find((x) => x.request_id === rid);
ok(s?.verified && s?.approved, "ตัวอย่างยืนยันและอนุมัติอัตโนมัติ");
ok(list.summary.approved >= 1, "สรุปนับตัวอย่างที่อนุมัติ");

// 3) ใช้/ไม่ใช้ โดยผู้ดูแล แล้วอ่านรูปรอบถัดไป
const off = await call(admin, "POST", `/api/admin/training/${s.id}`, { approved: false });
ok(off.status === 200 && off.json.approved === false, "ผู้ดูแลกดไม่ใช้ได้");
const on = await call(admin, "POST", `/api/admin/training/${s.id}`, { approved: true });
ok(on.status === 200 && on.json.approved === true, "ผู้ดูแลกดใช้ได้");

const r2 = await analyze(member);
ok(r2.status === "done", "อ่านรูปรอบสองเสร็จ");
if (r2.result.mode === "manual") console.log("หมายเหตุ: AI ใช้ไม่ได้ในรอบสอง ตกไปกรอกเอง:", r2.result.notes?.[0]);
ok((r2.result?.examples_used ?? 0) >= 1, `รอบสองใช้ตัวอย่าง ${r2.result?.examples_used} รูป`);
const tr = (await call(member, "GET", `/api/ai/traces/${r2.result.trace_id}`)).json;
ok(tr.steps?.some((x) => /ตัวอย่างที่คนยืนยัน [1-9]/.test(x.summary || "")), "trace บอกจำนวนตัวอย่างที่ใช้");
const list2 = (await call(admin, "GET", "/api/admin/training")).json;
ok(list2.items.find((x) => x.id === s.id)?.used_count >= (r2.result.mode === "manual" ? 0 : 1), "นับจำนวนครั้งที่ใช้ตัวอย่าง");

await call(admin, "PUT", "/api/admin/ai-settings", st0);
done();
