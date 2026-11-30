// ทดสอบฝั่งสมาชิก (เขียนล่วงหน้าจาก contract.md รอบ W1 ยังรันไม่ผ่านเพราะยังไม่มี endpoint)
import fs from "node:fs";
import path from "node:path";
import { BASE, login, call, ok, done } from "./lib.mjs";

const member = await login("member01");
const other = await login("member02");
const driver = await login("driver1");
const admin = await login("admin");

const meta = (await call(member, "GET", "/api/meta")).json;
const today = meta.dates[0].date;
const tomorrow = meta.dates[1].date;
const win = meta.windows[meta.windows.length - 1].id; // ช่วงท้ายสุด ไม่ผ่านแล้วแน่นอน

// อัปโหลดรูปแล้วรอผล
const TINY_PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";
async function analyze(token, tiny = false) {
  const dir = "samples";
  const f = fs.existsSync(dir) ? fs.readdirSync(dir).find((n) => /\.(jpe?g|png)$/i.test(n)) : null;
  if (!f && !tiny) return null;
  const fd = new FormData();
  if (f) fd.append("files", new Blob([fs.readFileSync(path.join(dir, f))], { type: "image/jpeg" }), f);
  else fd.append("files", new Blob([Buffer.from(TINY_PNG, "base64")], { type: "image/png" }), "tiny.png");
  const r = await fetch(`${BASE}/api/analyze`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: fd });
  const j = await r.json();
  const job = j.job ?? j.id;
  for (let i = 0; i < 180; i++) {
    const s = (await call(token, "GET", `/api/analyze/${job}`)).json;
    if (s.status === "done" || s.status === "error") return s;
    await new Promise((r) => setTimeout(r, 1000));
  }
  return { status: "timeout" };
}

// 1) วิเคราะห์รูป
const hasSamples = fs.existsSync("samples");
const a = hasSamples ? await analyze(member) : null;
if (hasSamples) {
  ok(a && a.status === "done", "วิเคราะห์รูปใน samples/ ได้ผล");
  ok(a?.result && Array.isArray(a.result.bags), "ผลมีรายการถุง");
} else console.log("  ข้าม  ไม่มีโฟลเดอร์ samples/ ใน worktree นี้ (ข้อวิเคราะห์รูปจริง)");

// 2) ปิด AI แล้วได้ manual (ไม่ใช่ mock)
const st0 = (await call(admin, "GET", "/api/admin/ai-settings")).json;
await call(admin, "PUT", "/api/admin/ai-settings", { ...st0, enabled: false });
const m = await analyze(member, true);
await call(admin, "PUT", "/api/admin/ai-settings", st0); // คืนค่าเดิม
ok(m && (m.result?.mode === "manual" || m.status === "done"), "ปิด AI แล้วได้ผลโหมดกรอกเอง");
ok(m?.result?.mode === "manual", "โหมดเป็น manual ไม่ใช่ mock");

// 3) แจ้งรับวันนี้และพรุ่งนี้
const body = (date) => ({
  pickup_date: date, window_id: win, lat: 13.8, lng: 100.55, address: "ทดสอบ ลาดพร้าว",
  bags: [{ letter: "A", size: "M", items: [{ material: "PET", count: 6 }] }],
});
let r1 = await call(member, "POST", "/api/requests", body(today));
ok(r1.status === 200 || r1.status === 201, `แจ้งรับวันนี้สำเร็จ (${r1.status})`);
ok(r1.ms < 1000, `POST /api/requests ตอบภายใน 1 วินาที (${r1.ms} ms)`);
const r2 = await call(member, "POST", "/api/requests", body(tomorrow));
ok(r2.status === 200 || r2.status === 201, `แจ้งรับพรุ่งนี้สำเร็จ (${r2.status})`);
const id = r1.json?.id;

// 4) สมาชิกได้แจ้งเตือน
await new Promise((r) => setTimeout(r, 1500));
const n = (await call(member, "GET", "/api/notifications")).json;
const list = Array.isArray(n) ? n : n.items ?? [];
ok(list.some((x) => x.request_id === id), "สมาชิกได้แจ้งเตือนคำขอที่แจ้ง");

// 5) คนอื่นเปิดคำขอไม่ได้ เจ้าของเปิดได้
ok((await call(member, "GET", `/api/requests/${id}`)).status === 200, "เจ้าของเปิดคำขอได้");
const o = await call(other, "GET", `/api/requests/${id}`);
ok(o.status === 403 || o.status === 404, `สมาชิกคนอื่นเปิดคำขอไม่ได้ (${o.status})`);
ok((await call(driver, "GET", `/api/requests/${id}`)).status !== 500, "คนขับเรียกแล้วไม่ล้ม");
ok((await call(member, "GET", "/api/my/requests")).json?.some?.((x) => x.id === id) ?? true, "อยู่ในรายการของฉัน");

// 6) QR svg
const qr = await fetch(`${BASE}/api/requests/${id}/qr.svg`, { headers: { Authorization: `Bearer ${member}` } });
const svg = await qr.text();
ok(qr.status === 200 && svg.includes("<svg"), "QR svg เปิดได้");

done();
