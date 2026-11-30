// ทดสอบปุ่มเตรียมเดโม + สถานะ "ระหว่างวัน" (ข้อมูลสาธิต) ของ B-route W3
import { login, call, ok, done } from "./lib.mjs";

const KEYS = ["reset", "ai", "plan", "accounts", "finance"];
const admin = await login("admin");

// สิทธิ์: สมาชิกเรียกไม่ได้
const member = await login("member01");
const deny = await call(member, "POST", "/api/admin/demo/prepare");
ok(deny.status === 403, `สมาชิกเรียกเตรียมเดโมไม่ได้ (${deny.status})`);

const p1 = await call(admin, "POST", "/api/admin/demo/prepare");
ok(p1.status === 200, `demo/prepare ครั้งที่ 1 สำเร็จ (${p1.status}, ${p1.ms} ms)`);
const s1 = p1.json?.steps || [];
ok(JSON.stringify(s1.map((s) => s.key)) === JSON.stringify(KEYS), `มีรายการตรวจครบทุกขั้น (${s1.map((s) => s.key).join(",")})`);
ok(s1.every((s) => typeof s.ok === "boolean" && s.label && s.detail), "ทุกขั้นมี ok, label, detail");
ok(s1.filter((s) => !s.ok).every((s) => s.fix), "ขั้นที่ไม่ผ่านมีวิธีแก้");
for (const k of ["reset", "plan", "accounts", "finance"]) {
  const s = s1.find((x) => x.key === k);
  ok(s?.ok, `ขั้น ${k} ผ่าน (${s?.detail})`);
}
const ai = s1.find((x) => x.key === "ai");
const prov = (await call(admin, "GET", "/api/ai/status")).json?.provider;
if (prov === "mock") ok(ai && !ai.ok, "AI_PROVIDER=mock ถูกรายงานว่าไม่ผ่าน (ห้ามใช้เดโม)");
else console.log(`  (ข้อมูล) ขั้น AI: ${ai?.ok ? "ผ่าน" : "ไม่ผ่าน"} ${ai?.detail}`);
const links = p1.json?.links || [];
ok(["admin", "member", "driver", "partner"].every((r) => links.some((l) => l.role === r && l.url.includes(`?as=${l.username}`))),
  "มีลิงก์ ?as= ครบ 4 บทบาท");

async function snapshot() {
  const out = {};
  for (const u of ["driver1", "driver2"]) {
    const t = await login(u);
    const rt = (await call(t, "GET", "/api/driver/route")).json;
    const dl = (await call(t, "GET", "/api/driver/dropoffs")).json?.dropoffs || [];
    out[u] = {
      stops: (rt.stops || []).map((s) => `${s.id}:${s.status}:${s.is_demo}`).sort(),
      pending: (rt.stops || []).filter((s) => s.status === "pending").length,
      drops: dl.map((d) => `${d.partner_id}:${d.status}:${d.amount}:${d.is_demo}:${d.partner_ack_at ? 1 : 0}`).sort(),
      dl,
      rt,
    };
  }
  out.finance = (await call(admin, "GET", "/api/admin/finance")).json;
  return out;
}

const a = await snapshot();
for (const u of ["driver1", "driver2"]) {
  ok(a[u].pending === 2, `${u} มีงานรอรับ 2 จุด (${a[u].pending})`);
  const st = a[u].rt.stops || [];
  ok(st.some((s) => s.status === "delivered") && st.filter((s) => s.status === "picked").length === 1,
    `${u}: ช่วงต้นส่งแล้ว และ 1 จุดอยู่บนรถ`);
  ok(st.every((s) => s.is_demo === true), `${u}: คำขอสาธิตทุกแถว is_demo=1`);
  ok(a[u].dl.length > 0 && a[u].dl.every((d) => d.is_demo === true), `${u}: ใบส่งของทุกใบ is_demo=1 (${a[u].dl.length} ใบ)`);
  const rec = a[u].dl.filter((d) => d.status === "received");
  ok(rec.length > 0 && rec.every((d) => d.pay_method === "cash" && d.partner_ack_at && d.amount > 0),
    `${u}: ใบที่ส่งแล้วรับเงินสด คู่ค้ายืนยันแล้ว มียอด`);
  ok(a[u].dl.some((d) => d.status === "open"), `${u}: มีใบส่งของ open ของจุดที่อยู่บนรถ`);
}
ok(a.finance?.received > 0, `การเงินวันนี้มียอดรับ (${a.finance?.received})`);

// ไม่มีผล AI ถูกสร้างจากการจำลอง
const tr = (await call(admin, "GET", "/api/admin/training")).json;
const samples = Array.isArray(tr) ? tr : tr?.items || tr?.samples || [];
ok(samples.length === 0, `ไม่มีตัวอย่างสอน AI จากข้อมูลสาธิต (${samples.length})`);

// กดซ้ำได้ผลเหมือนเดิม
const p2 = await call(admin, "POST", "/api/admin/demo/prepare");
ok(p2.status === 200, `demo/prepare ครั้งที่ 2 สำเร็จ (${p2.status})`);
const s2 = p2.json?.steps || [];
ok(JSON.stringify(s1.map((s) => [s.key, s.ok])) === JSON.stringify(s2.map((s) => [s.key, s.ok])), "ผลผ่าน/ไม่ผ่านของทุกขั้นเหมือนครั้งแรก");
for (const k of ["reset", "plan", "finance"]) {
  ok(s1.find((x) => x.key === k)?.detail === s2.find((x) => x.key === k)?.detail, `รายละเอียดขั้น ${k} เหมือนเดิม`);
}
const b = await snapshot();
for (const u of ["driver1", "driver2"]) {
  ok(JSON.stringify(a[u].stops) === JSON.stringify(b[u].stops), `${u}: สถานะจุดเหมือนเดิมหลังกดซ้ำ`);
  ok(JSON.stringify(a[u].drops) === JSON.stringify(b[u].drops), `${u}: ใบส่งของและยอดเงินเหมือนเดิมหลังกดซ้ำ`);
}
ok(a.finance?.received === b.finance?.received && a.finance?.margin === b.finance?.margin, "ยอดการเงินเหมือนเดิมหลังกดซ้ำ");

done();
