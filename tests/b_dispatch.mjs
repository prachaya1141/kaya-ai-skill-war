// ทดสอบการจัดรถ (เขียนล่วงหน้าตาม contract.md รอบ W1 รอรวมงานกับ dispatch จริงของ W2)
import { BASE, login, call, ok, done } from "./lib.mjs";

const admin = await login("admin");
const member = await login("member01");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const stopsOf = (p) => (p?.routes || []).reduce((n, r) => n + (r.stops?.length || 0), 0);
const dash = async (d) => (await call(admin, "GET", `/api/admin/dashboard?date=${d}`)).json;

const rs = await call(admin, "POST", "/api/admin/reset");
ok(rs.status === 200, `reset สำเร็จ (${rs.status})`);
const meta = (await call(admin, "GET", "/api/meta")).json;
const today = meta.dates[0].date, tomorrow = meta.dates[1].date;

// 1) รถ 2 คันรับครบทุกจุดของพรุ่งนี้ (วันนี้ seed จำลองสถานะ "ระหว่างวัน" แล้ว จึงเหลือจุดน้อย)
await call(admin, "POST", `/api/admin/replan?date=${today}`);
await call(admin, "POST", `/api/admin/replan?date=${tomorrow}`);
const p0 = await dash(today);
const plan0 = p0?.plan ?? p0;
ok((plan0.routes || []).length === 2, "วันนี้มี 2 เส้นทาง");
const pt0 = await dash(tomorrow);
const planT0 = pt0?.plan ?? pt0;
const nT = stopsOf(planT0);
ok(nT >= 10 && (planT0.dropped || []).length === 0, `รถ 2 คันรับครบทุกจุดของพรุ่งนี้ (ได้ ${nT})`);

// 2) แผนพรุ่งนี้แยกจากวันนี้
const pt = await dash(tomorrow);
const planT = pt?.plan ?? pt;
ok(planT.date === tomorrow && plan0.date === today, "แผนแต่ละวันมี date ของตัวเอง");
ok(stopsOf(planT) !== stopsOf(plan0) || JSON.stringify(planT.routes) !== JSON.stringify(plan0.routes), "แผนพรุ่งนี้ไม่ใช่แผนเดียวกับวันนี้");

// 3) สร้างคำขอของเองให้เกินความจุรถ 1 คัน (วันที่ seed ไว้ไม่พอ) แล้วปิดรถ 1 คัน ต้องมี dropped
for (let i = 0; i < 8; i++) {
  const r = await call(member, "POST", "/api/requests", {
    pickup_date: tomorrow, window_id: meta.windows[0].id, lat: 13.80 + i * 0.004, lng: 100.56, address: `ทดสอบความจุ ${i + 1}`,
    bags: [{ letter: "A", size: "L", items: [{ material: "PET", count: 6 }] }, { letter: "B", size: "L", items: [{ material: "PAPER", count: 6 }] }, { letter: "C", size: "L", items: [{ material: "ALU", count: 6 }] }],
  });
  ok(r.status === 200 || r.status === 201, `สร้างคำขอทดสอบความจุ ${i + 1} (${r.status})`);
}
await sleep(3000);
const off = await call(admin, "POST", "/api/admin/vehicles/2", { active: false });
ok(off.status === 200, `ปิดรถคันที่ 2 (${off.status})`);
await call(admin, "POST", `/api/admin/replan?date=${tomorrow}`);
const p1 = await dash(tomorrow);
const plan1 = p1?.plan ?? p1;
ok((plan1.dropped || []).length > 0, `ปิดรถ 1 คันแล้วมีจุดที่จัดไม่ลง (dropped ${(plan1.dropped || []).length})`);
ok((plan1.routes || []).every((r) => r.vehicle_id !== 2 || !r.stops?.length), "รถที่ปิดไม่มีจุดรับ");
await call(admin, "POST", "/api/admin/vehicles/2", { active: true });

// 4) SSE: request_created ทันที plan_updated ภายใน 10 วินาที
const tok = admin;
const seen = {};
const ac = new AbortController();
const t0 = Date.now();
(async () => {
  try {
    const res = await fetch(`${BASE}/api/events?token=${tok}`, { signal: ac.signal });
    const dec = new TextDecoder();
    let buf = "";
    for await (const chunk of res.body) {
      buf += dec.decode(chunk, { stream: true });
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {
        const block = buf.slice(0, i); buf = buf.slice(i + 2);
        const ev = /^event: (.+)$/m.exec(block)?.[1];
        if (ev && !(ev in seen)) seen[ev] = Date.now() - t0;
      }
    }
  } catch {}
})();
await sleep(500);
const win = meta.windows[meta.windows.length - 1].id;
const t1 = Date.now();
const rq = await call(member, "POST", "/api/requests", {
  pickup_date: tomorrow, window_id: win, lat: 13.8, lng: 100.55, address: "ทดสอบ ลาดพร้าว",
  bags: [{ letter: "A", size: "M", items: [{ material: "PET", count: 6 }] }],
});
ok(rq.status === 200 || rq.status === 201, `สมาชิกแจ้งรับ (${rq.status})`);
for (let i = 0; i < 12 && !("plan_updated" in seen && "request_created" in seen); i++) await sleep(1000);
ac.abort();
ok("request_created" in seen && seen.request_created - (t1 - t0) < 2000, "ผู้ดูแลได้ SSE request_created ทันที");
ok("plan_updated" in seen && seen.plan_updated - (t1 - t0) < 10000, "ผู้ดูแลได้ SSE plan_updated ภายใน 10 วินาที");

// 5) คำสั่งผู้จัดรถ: เสนอเท่านั้น ไม่เปลี่ยนสถานะจนกว่าจะ confirm, trace 3 ขั้น
await call(admin, "POST", "/api/admin/reset");
const cm = await call(admin, "POST", "/api/admin/command", { text: "รถคันที่ 2 เสีย", date: today });
ok(cm.status === 200 && cm.json.action === "deactivate_vehicle", `command เสนอปิดรถ (${cm.status} ${cm.json?.action})`);
const vs = (await dash(today)).vehicles;
ok(vs.every((v) => v.active), "command ยังไม่เปลี่ยนสถานะรถก่อน confirm");
ok(cm.json.trace_id && (cm.json.steps || []).map((s) => s.step).join() === "classify,retrieve,generate", "command มี 3 ขั้น classify,retrieve,generate");
const tr = await call(admin, "GET", `/api/ai/traces/${cm.json.trace_id}`);
const trSteps = (Array.isArray(tr.json) ? tr.json : tr.json?.steps || tr.json?.calls || []).map((s) => s.step);
ok(tr.status === 200 && ["classify", "retrieve", "generate"].every((x) => trSteps.includes(x)), `trace ของ command มี 3 ขั้น (${trSteps})`);
const cf = await call(admin, "POST", "/api/admin/command/confirm", { action: cm.json.action, vehicle_id: cm.json.vehicle_id, reason: cm.json.reason, text: "รถคันที่ 2 เสีย", mode: cm.json.mode, date: today });
ok(cf.status === 200, `confirm สำเร็จ (${cf.status})`);
ok((await dash(today)).vehicles.some((v) => !v.active), "confirm แล้วรถถูกปิด");
await call(admin, "POST", "/api/admin/vehicles/2", { active: true });
done();
