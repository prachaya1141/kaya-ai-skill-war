// ทดสอบใบส่งของและการรับเงิน (เขียนล่วงหน้าตาม contract.md รอบ W1 รอรวมงานกับ dropoff จริงของ W2)
import { login, call, ok, done } from "./lib.mjs";

const admin = await login("admin");
const driver = await login("driver1");
const round2 = (x) => Math.floor(x * 100 + 0.5) / 100;
const pos = (o) => ({ lat: o.lat, lng: o.lng, simulated_position: true });

await call(admin, "POST", "/api/admin/reset");
const today = (await call(admin, "GET", "/api/meta")).json.dates[0].date;

const list = (await call(driver, "GET", "/api/driver/dropoffs")).json;
const arr = Array.isArray(list) ? list : list?.dropoffs || [];
ok(arr.length >= 2, `คนขับมีใบส่งของอย่างน้อย 2 ใบ (${arr.length})`);
const open = arr.filter((d) => d.status === "open");
const A = open[0], B = open[1];
ok(!!A && !!B, "มีใบส่งของสถานะ open อย่างน้อย 2 ใบ");

if (A && B) {
  const detail = async (d) => (await call(driver, "GET", `/api/driver/dropoffs/${d.id}`)).json;
  const dA = await detail(A);
  const items = (dA.items || []).map((i) => ({ material: i.material, weighed_kg: i.load_kg }));

  // 1) ส่งมอบก่อนยืนยันจุดไม่ได้
  const early = await call(driver, "POST", `/api/driver/dropoffs/${A.id}/receive`, { items, pay_method: "cash", pay_ref: "" });
  ok(early.status >= 400 && early.status < 500, `ส่งมอบก่อนยืนยันจุดถูกปฏิเสธ (${early.status})`);

  // 2) QR ของใบอื่นถูกปฏิเสธ
  const wrong = await call(driver, "POST", `/api/driver/dropoffs/${A.id}/confirm`, { code: `YKD1:${B.id}:${B.code6 ?? "AAAAAA"}`, ...pos(dA) });
  ok(wrong.status >= 400 && wrong.status < 500, `QR ของใบอื่นถูกปฏิเสธ (${wrong.status})`);

  // 3) ยืนยันด้วย QR ที่ถูก
  const code6 = dA.code6 ?? A.code6;
  const good = await call(driver, "POST", `/api/driver/dropoffs/${A.id}/confirm`, { code: `YKD1:${A.id}:${code6}`, ...pos(dA) });
  ok(good.status === 200, `ยืนยันจุดด้วย QR ที่ถูกต้อง (${good.status})`);

  // 4) ยอดเงิน = น้ำหนักที่ชั่ง × ราคา (ปัดครึ่งขึ้น) และน้ำหนักต่างเกิน 5% ติดธง
  const dA2 = await detail(A);
  const weighed = (dA2.items || []).map((i, k) => ({ material: i.material, weighed_kg: k === 0 ? round2(i.load_kg * 1.2) : i.load_kg }));
  const rc = await call(driver, "POST", `/api/driver/dropoffs/${A.id}/receive`, { items: weighed, pay_method: "cash", pay_ref: "" });
  ok(rc.status === 200, `บันทึกรับของและเงิน (${rc.status})`);
  const fin = (await call(driver, "GET", `/api/driver/dropoffs/${A.id}`)).json;
  const expect = round2((fin.items || []).reduce((s, i) => s + (i.weighed_kg ?? 0) * (i.price_per_kg ?? 0), 0));
  ok(Math.abs((fin.amount ?? -1) - expect) < 0.005, `ยอดเงิน ${fin.amount} = Σ น้ำหนักที่ชั่ง × ราคา (${expect})`);
  ok(fin.status === "received", "สถานะใบส่งของเป็น received");
  const flags = JSON.stringify(fin.flags ?? []);
  ok(flags.includes("weight") || flags.includes("diff"), "น้ำหนักต่างเกิน 5% ติดธง");

  // 5) finance ตรงกับใบส่งของ
  const f = (await call(admin, "GET", `/api/admin/finance?date=${today}`)).json;
  const rows = f?.dropoffs || f?.rows || [];
  const row = rows.find((r) => r.id === A.id);
  ok(!!row && Math.abs((row.amount ?? -1) - fin.amount) < 0.005, "finance ตรงกับยอดของใบส่งของ");
  const recvTotal = round2(rows.filter((r) => r.status === "received").reduce((s, r) => s + (r.amount || 0), 0));
  ok(f?.received === undefined || Math.abs(f.received - recvTotal) < 0.01, "ยอด 'รับแล้ว' ใน finance = ผลรวมใบที่รับแล้ว");

  // 6) คู่ค้ายืนยันยอดได้
  const pu = await login(`partner${A.partner_id}`);
  const ack = await call(pu, "POST", `/api/partner/dropoffs/${A.id}/ack`, {});
  ok(ack.status === 200, `คู่ค้ายืนยันยอดได้ (${ack.status})`);

  // 7) ส่งครบทุกใบของรถแล้ว คำขอที่เกี่ยวข้องต้องเป็น delivered
  const ids = new Set();
  for (const d of arr) {
    const x = await detail(d);
    for (const r of x.request_ids || (x.requests || []).map((q) => q.id ?? q)) ids.add(r);
    if (d.id === A.id || x.status === "received") continue;
    if (x.status === "open") {
      const c = await call(driver, "POST", `/api/driver/dropoffs/${d.id}/confirm`, { code: `YKD1:${d.id}:${x.code6 ?? d.code6}`, ...pos(x) });
      if (c.status !== 200) continue;
    }
    const y = await detail(d);
    await call(driver, "POST", `/api/driver/dropoffs/${d.id}/receive`, { items: (y.items || []).map((i) => ({ material: i.material, weighed_kg: i.load_kg })), pay_method: "cash", pay_ref: "" });
  }
  const all = await Promise.all(arr.map(detail));
  const allRecv = all.every((x) => x.status === "received");
  ok(allRecv, "ใบส่งของของรถรับครบทุกใบ");
  let bad = 0;
  for (const id of ids) if ((await call(admin, "GET", `/api/requests/${id}`)).json?.status !== "delivered") bad++;
  ok(ids.size > 0 && bad === 0, `คำขอที่ส่งครบเป็น delivered (${ids.size} คำขอ ไม่ใช่ ${bad})`);
}
done();
