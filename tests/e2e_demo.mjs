// เดินเส้นทางเดโมทั้งหมดผ่าน API ในสคริปต์เดียว (A-core W3)
// reset → แจ้งรับ → plan_updated → คนขับเห็นงาน → confirm → pickup → ใบส่งของ → confirm → receive → คู่ค้า ack → finance → แจ้งเตือน
import { BASE, login, call, ok, done } from "./lib.mjs";

const round2 = (x) => Math.floor(x * 100 + 0.5) / 100;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const t0 = Date.now();
let tStep = Date.now();
const step = (name) => {
  const now = Date.now();
  console.log(`\n[${((now - t0) / 1000).toFixed(1)}s | +${now - tStep} ms] ${name}`);
  tStep = now;
};
// ข้อที่ endpoint ยังไม่มี (404/405) ให้ถือว่า "รอรวมงาน" ไม่ใช่ล้ม
const pending = [];
const wait = (what, owner) => { pending.push(`${what} (${owner})`); console.log(`  รอรวมงาน  ${what} [เลน ${owner}]`); };
const fail = (cond, msg, endpoint, owner) => ok(cond, cond ? msg : `${msg} — endpoint ${endpoint} เลนเจ้าของ ${owner}`);

// SSE ตัวอ่านเหตุการณ์ (fetch stream)
function listen(token) {
  const events = [];
  const ctl = new AbortController();
  (async () => {
    try {
      const res = await fetch(`${BASE}/api/events?token=${token}`, { signal: ctl.signal });
      const dec = new TextDecoder();
      let buf = "";
      for await (const chunk of res.body) {
        buf += dec.decode(chunk, { stream: true });
        let i;
        while ((i = buf.indexOf("\n\n")) >= 0) {
          const block = buf.slice(0, i); buf = buf.slice(i + 2);
          const ev = /^event: (.+)$/m.exec(block)?.[1];
          const data = /^data: (.*)$/m.exec(block)?.[1];
          if (ev) { let j = null; try { j = JSON.parse(data); } catch {} events.push({ ev, data: j, at: Date.now() }); }
        }
      }
    } catch {}
  })();
  return { events, close: () => ctl.abort() };
}
async function until(fn, ms = 20000, every = 300) {
  const end = Date.now() + ms;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await sleep(every); }
  return null;
}

step("reset");
const admin = await login("admin");
const rs = await call(admin, "POST", "/api/admin/reset");
fail(rs.status === 200, `reset (${rs.ms} ms)`, "POST /api/admin/reset", "B-dash/A-core");

const member = await login("member01");
const meta = (await call(member, "GET", "/api/meta")).json;
const today = meta.dates[0].date;
const win = meta.windows[meta.windows.length - 1].id;
const sse = listen(member);
await sleep(500);
const sseAdmin = listen(admin);
await sleep(300);

step("สมาชิกแจ้งรับวันนี้ (ถุงกรอกเอง)");
const mark = Date.now();
const created = await call(member, "POST", "/api/requests", {
  pickup_date: today, window_id: win, lat: 13.8, lng: 100.55, address: "e2e เดโมครบเส้นทาง",
  bags: [{ letter: "A", size: "M", items: [{ material: "PET", count: 10 }, { material: "ALU", count: 6 }] }],
});
fail(created.status === 200 || created.status === 201, `สร้างคำขอ (${created.status}, ${created.ms} ms)`, "POST /api/requests", "A-flow");
ok(created.ms < 1000, `POST /api/requests ตอบ < 1 วินาที (${created.ms} ms)`);
const rid = created.json?.id;
if (!rid) { console.log("สร้างคำขอไม่ได้ หยุดทดสอบ"); done(); }

step("รอ SSE plan_updated");
const gotPlan = await until(() => sseAdmin.events.find((e) => e.ev === "plan_updated" && e.at >= mark), 20000);
fail(!!gotPlan, `ได้ plan_updated (${gotPlan ? gotPlan.at - mark : "-"} ms)`, "SSE plan_updated (dispatch.replan)", "B-route");
ok(!!sse.events.find((e) => e.ev === "hello"), "SSE ส่ง hello ตอนเชื่อมต่อ");
ok(!!sseAdmin.events.find((e) => e.ev === "request_created" && e.data?.id === rid), "ได้ request_created");

step("คนขับเห็นงานพร้อมป้ายใหม่");
const detail = (await call(member, "GET", `/api/requests/${rid}`)).json;
await until(async () => (await call(member, "GET", `/api/requests/${rid}`)).json?.vehicle_id, 15000);
const req = (await call(member, "GET", `/api/requests/${rid}`)).json;
const vid = req?.vehicle_id;
fail(!!vid, `คำขอถูกจัดให้รถ ${vid}`, "GET /api/requests/{id} vehicle_id", "B-route");
const driver = await login(`driver${vid}`);
const route = (await call(driver, "GET", `/api/driver/route?date=${today}`)).json;
const stop = (route.stops || []).find((s) => s.id === rid);
fail(!!stop, "คนขับเห็นจุดของคำขอ", "GET /api/driver/route", "A-core");
ok(stop?.is_new === true, "จุดมีป้ายใหม่ (is_new)");
ok((route.new_count ?? 0) >= 1, `new_count >= 1 (${route.new_count})`);

step("คนขับ confirm ด้วยรหัส 6 ตัว");
const code6 = detail.code6;
ok(/^[A-Z2-9]{6}$/.test(code6 || ""), `รหัส 6 ตัวไม่มี 0 O 1 I (${code6})`);
const cf = await call(driver, "POST", `/api/driver/stops/${rid}/confirm`, { code: code6, lat: 13.8, lng: 100.55, simulated_position: "at_pin" });
fail(cf.status === 200, `ยืนยันจุด (${cf.status}, ${cf.ms} ms)`, "POST /api/driver/stops/{id}/confirm", "A-core");

step("pickup ครบทุกถุง");
const sd = (await call(driver, "GET", `/api/driver/stops/${rid}`)).json;
const bags = (sd.bags || []).map((b) => ({ id: b.id, found: true, mismatch: false, actual_kg: 2.5 }));
ok(bags.length >= 1, `มีถุงให้ตรวจ ${bags.length} ถุง`);
const pk = await call(driver, "POST", `/api/driver/stops/${rid}/pickup`, { bags, actual_kg: 2.5 * bags.length });
fail(pk.status === 200, `รับของ (${pk.status}, ${pk.ms} ms)`, "POST /api/driver/stops/{id}/pickup", "A-core");
const pickedKg = pk.json?.actual_kg ?? 0;
ok(Math.abs((pk.json?.points ?? -1) - pickedKg * 10) < 1e-6, `แต้ม = กก. × 10 (${pk.json?.points}/${pickedKg})`);

step("คนขับเห็นใบส่งของ");
const mine = async () => {
  const l = (await call(driver, "GET", `/api/driver/dropoffs?date=${today}`)).json;
  return (l?.dropoffs || []).find((d) => d.request_ids?.includes(rid) && d.status === "open");
};
const dropoff = await until(mine, 20000);
fail(!!dropoff, `พบใบส่งของที่มีคำขอ #${rid} (id ${dropoff?.id})`, "GET /api/driver/dropoffs (dropoff.sync)", "B-drop");
if (!dropoff) { sse.close(); sseAdmin.close(); done(); }
const beforeFin = (await call(admin, "GET", `/api/admin/finance?date=${today}`)).json;

step("confirm ด้วยรหัสของใบ");
const dd = (await call(driver, "GET", `/api/driver/dropoffs/${dropoff.id}`)).json;
const cd = await call(driver, "POST", `/api/driver/dropoffs/${dropoff.id}/confirm`,
  { code: `YKD1:${dropoff.id}:${dd.code6}`, lat: dd.lat, lng: dd.lng, simulated_position: true });
fail(cd.status === 200, `ยืนยันใบส่งของ (${cd.status}, ${cd.ms} ms)`, "POST /api/driver/dropoffs/{id}/confirm", "B-drop");

step("receive พร้อมน้ำหนักรายวัสดุ");
const dd2 = (await call(driver, "GET", `/api/driver/dropoffs/${dropoff.id}`)).json;
const items = (dd2.items || []).map((i) => ({ material: i.material, weighed_kg: i.load_kg }));
const rc = await call(driver, "POST", `/api/driver/dropoffs/${dropoff.id}/receive`, { items, pay_method: "cash", pay_ref: "" });
fail(rc.status === 200, `บันทึกรับของและเงิน (${rc.status}, ${rc.ms} ms)`, "POST /api/driver/dropoffs/{id}/receive", "B-drop");
const done1 = (await call(driver, "GET", `/api/driver/dropoffs/${dropoff.id}`)).json;
const expectAmt = round2((done1.items || []).reduce((s, i) => s + (i.weighed_kg ?? 0) * (i.price_per_kg ?? 0), 0));
ok(done1.status === "received", "ใบส่งของเป็น received");
ok(Math.abs((done1.amount ?? -1) - expectAmt) < 0.005, `ยอดเงิน ${done1.amount} = Σ น้ำหนัก × ราคา (${expectAmt})`);

step("คู่ค้า ack");
const partner = await login(`partner${dropoff.partner_id}`);
const ack = await call(partner, "POST", `/api/partner/dropoffs/${dropoff.id}/ack`, {});
fail(ack.status === 200, `คู่ค้ายืนยันยอด (${ack.status}, ${ack.ms} ms)`, "POST /api/partner/dropoffs/{id}/ack", "B-drop");

step("finance ของวันนี้");
const fin = (await call(admin, "GET", `/api/admin/finance?date=${today}`)).json;
const diff = round2((fin?.received ?? 0) - (beforeFin?.received ?? 0));
ok(Math.abs(diff - (done1.amount ?? 0)) < 0.01, `รายรับเพิ่ม ${diff} = ยอดของใบ ${done1.amount}`);
ok(fin?.margin !== undefined, `มีส่วนต่าง margin ${fin?.margin}`);

step("สมาชิกได้แจ้งเตือนครบ");
await sleep(500);
const n = (await call(member, "GET", "/api/notifications")).json;
const kinds = (n.items || []).filter((x) => x.request_id === rid).map((x) => x.kind);
console.log("  แจ้งเตือนของคำขอนี้:", kinds.join(", "));
ok(kinds.includes("driver_arrived"), "แจ้งเตือน: คนขับถึงจุด");
ok(kinds.includes("picked"), "แจ้งเตือน: รับของแล้ว");
const gotNotifySse = sse.events.filter((e) => e.ev === "notify").length;
ok(gotNotifySse >= 2, `SSE notify ถึงสมาชิก ${gotNotifySse} ครั้ง`);
const delivered = (await call(member, "GET", `/api/requests/${rid}`)).json?.status;
console.log(`  สถานะคำขอสุดท้าย: ${delivered}`);
ok(["picked", "delivered"].includes(delivered), "สถานะคำขอเป็น picked/delivered");

sse.close(); sseAdmin.close();
console.log(`\nรวมเวลา ${((Date.now() - t0) / 1000).toFixed(1)} วินาที`);
if (pending.length) console.log("รอรวมงาน:", pending.join("; "));
done();
