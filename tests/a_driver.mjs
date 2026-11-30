// ทดสอบฝั่งคนขับตามสถานะคำขอ (เขียนล่วงหน้าจาก contract.md รอบ W1 ยังรันไม่ผ่านเพราะยังไม่มี endpoint)
import { BASE, login, call, ok, done } from "./lib.mjs";

const member = await login("member01");
const meta = (await call(member, "GET", "/api/meta")).json;
const today = meta.dates[0].date;
const tomorrow = meta.dates[1].date;
const win = meta.windows[meta.windows.length - 1].id;

const mk = async (date, lat = 13.8) =>
  (await call(member, "POST", "/api/requests", {
    pickup_date: date, window_id: win, lat, lng: 100.55, address: "ทดสอบคนขับ",
    bags: [{ letter: "A", size: "S", items: [{ material: "PET", count: 4 }] }],
  })).json;
const qrOf = async (r) => {
  const d = (await call(member, "GET", `/api/requests/${r.id}`)).json;
  return `YK1:${r.id}:${d.code6}`;
};
const pos = (r) => ({ lat: r.lat ?? 13.8, lng: r.lng ?? 100.55, simulated_position: "at_pin" });

const A = await mk(today);
const B = await mk(today, 13.81);
const T = await mk(tomorrow);
await new Promise((r) => setTimeout(r, 4000)); // รอจัดเส้นทางเบื้องหลัง

// planner อาจจัดไปรถคันไหนก็ได้ จึงล็อกอินเป็นคนขับของรถที่ได้รับงานนั้น (driver<vehicle_id>)
const tokens = {};
const driverOf = async (r) => {
  let d;
  for (let i = 0; i < 30; i++) { // รอ planner กำหนดรถ (สูงสุด ~30 วินาที)
    d = (await call(member, "GET", `/api/requests/${r.id}`)).json;
    if (d.vehicle_id) break;
    await new Promise((x) => setTimeout(x, 1000));
  }
  const name = `driver${d.vehicle_id ?? 1}`;
  return (tokens[name] ??= await login(name));
};
const dA = await driverOf(A), dB = await driverOf(B), dT = await driverOf(T);

// รับของก่อนยืนยันไม่ได้
const early = await call(dA, "POST", `/api/driver/stops/${A.id}/pickup`, { bags: [], actual_kg: 1 });
ok(early.status >= 400 && early.status < 500, `รับของก่อนยืนยันจุดไม่ได้ (${early.status})`);

// QR ของจุดอื่นถูกปฏิเสธ บอกว่าเป็นคำขอไหน
const wrong = await call(dA, "POST", `/api/driver/stops/${A.id}/confirm`, { code: await qrOf(B), ...pos(A) });
ok(wrong.status >= 400 && wrong.status < 500, `QR จุดอื่นถูกปฏิเสธ (${wrong.status})`);
ok(JSON.stringify(wrong.json).includes(String(B.id)), "ข้อความบอกว่าเป็นของคำขอไหน");

// วันพรุ่งนี้ยืนยันไม่ได้
const fut = await call(dT, "POST", `/api/driver/stops/${T.id}/confirm`, { code: await qrOf(T), ...pos(T) });
ok(fut.status === 409, `คำขอวันพรุ่งนี้ยืนยันไม่ได้ 409 (${fut.status})`);

// ยืนยันถูกจุด แล้วรับของ
const cf = await call(dA, "POST", `/api/driver/stops/${A.id}/confirm`, { code: await qrOf(A), ...pos(A) });
ok(cf.status === 200, `ยืนยันจุดสำเร็จ (${cf.status})`);
const detail = (await call(dA, "GET", `/api/driver/stops/${A.id}`)).json;
const bags = (detail.bags ?? []).map((b) => ({ id: b.id, found: true, mismatch: false, actual_kg: 2.5 }));
const pk = await call(dA, "POST", `/api/driver/stops/${A.id}/pickup`, { bags, actual_kg: 2.5 });
ok(pk.status === 200, `รับของสำเร็จ (${pk.status})`);
const after = (await call(member, "GET", `/api/requests/${A.id}`)).json;
ok(after.status === "picked", "สถานะเป็น picked");
ok(Math.abs((after.points ?? -1) - (after.actual_kg ?? 0) * 10) < 1e-6 && after.actual_kg > 0, `แต้ม = น้ำหนักจริง × 10 (${after.points}/${after.actual_kg})`);

// สมาชิกได้แจ้งเตือน
const n = (await call(member, "GET", "/api/notifications")).json;
const list = Array.isArray(n) ? n : n.items ?? [];
ok(list.some((x) => x.request_id === A.id), "สมาชิกได้แจ้งเตือนหลังรับของ");

// ป้ายใหม่หายหลังรับทราบ
const route = (await call(dB, "GET", `/api/driver/route?date=${today}`)).json;
const stop = (route.stops ?? route.routes?.[0]?.stops ?? []).find((s) => s.id === B.id);
if (stop) {
  ok(stop.is_new === true || stop.new === true || stop.driver_ack_vehicle == null, "จุดใหม่มีป้ายใหม่ก่อนรับทราบ");
  await call(dB, "POST", `/api/driver/stops/${B.id}/ack`);
  const r2 = (await call(dB, "GET", `/api/driver/route?date=${today}`)).json;
  const s2 = (r2.stops ?? r2.routes?.[0]?.stops ?? []).find((s) => s.id === B.id);
  ok(s2 && !(s2.is_new || s2.new), "ป้ายใหม่หายหลังรับทราบ");
} else ok(false, "จุด B อยู่ในเส้นทางของคนขับ");

done();
