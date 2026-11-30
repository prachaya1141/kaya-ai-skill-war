// ทดสอบแจ้งรับแทน (Inclusive Design ข้อ 1): propose ไม่สร้างคำขอ · confirm สร้างแทนสมาชิกและบันทึกผู้แจ้ง
// ถ้า .env ตั้ง AI_PROVIDER=mock ผลเป็นผลจำลองของสคริปต์ทดสอบ · ถ้าไม่มี AI ต้องตกเป็นโหมดกรอกเอง (ไม่เป็น mock)
import { login, call, ok, done } from "./lib.mjs";

const admin = await login("admin");
const member = await login("member01");
const driver = await login("driver1");

const mem = (await call(admin, "GET", "/api/admin/assisted/members")).json;
ok(Array.isArray(mem) && mem.length > 0, "ดึงรายชื่อสมาชิกได้");
const m = mem.find((x) => x.has_location) || mem[0];
const myBefore = (await call(await login("member01"), "GET", "/api/my/requests")).json.length;
const target = (await call(admin, "GET", "/api/admin/assisted/members")).json.find((x) => x.display_name.includes("01")) || m;

// สิทธิ์
ok((await call(member, "POST", "/api/admin/assisted/propose", { text: "ขวดน้ำสองถุง" })).status === 403, "สมาชิกเรียก propose ไม่ได้ (403)");
ok((await call(driver, "POST", "/api/admin/assisted/confirm", {})).status === 403, "คนขับเรียก confirm ไม่ได้ (403)");
ok((await call(admin, "POST", "/api/admin/assisted/propose", { text: " " })).status === 400, "ข้อความว่างถูกปฏิเสธ (400)");

// propose
const p = await call(admin, "POST", "/api/admin/assisted/propose", { text: "ยายมีขวดน้ำสองถุง กล่องอีกถุง ขอพรุ่งนี้ช่วงบ่าย", member_id: target.id });
ok(p.status === 200, `propose ตอบ 200 (${p.status})`);
const r = p.json || {};
ok(Array.isArray(r.steps) && r.steps.map((s) => s.step).join() === "classify,retrieve,generate", "มี 3 ขั้น classify→retrieve→generate");
ok(["ai", "ai_local", "mock", "manual"].includes(r.mode), `mode = ${r.mode}`);
if (r.mode === "manual") ok(!!r.error && r.advice.source !== "mock", "ไม่มี AI: บอกเหตุผลและไม่ใช้ผลจำลอง");
const tr = await call(admin, "GET", `/api/ai/traces/${r.trace_id}`);
ok(tr.status === 200, "ดู trace ด้วย trace_id เดียวได้");
const steps = (tr.json?.steps ?? tr.json?.calls ?? tr.json ?? []);
ok(Array.isArray(steps) && steps.length >= 2, `ai_calls บันทึกตาม trace_id (${steps.length} แถว)`);

// propose ต้องไม่สร้างคำขอ
const after = (await call(await login("member01"), "GET", "/api/my/requests")).json.length;
ok(after === myBefore, "propose ไม่สร้างคำขอ");

// confirm
const noMem = await call(admin, "POST", "/api/admin/assisted/confirm", { bags: [{ size: "M", items: [{ material: "PET", count: 3 }] }], window_id: 3 });
ok(noMem.status === 400, "confirm ไม่เลือกสมาชิกถูกปฏิเสธ (400)");
const empty = await call(admin, "POST", "/api/admin/assisted/confirm", { member_id: target.id, bags: [], window_id: 3 });
ok(empty.status === 400, "confirm ไม่มีของถูกปฏิเสธ (400)");
const today = (await call(admin, "GET", "/api/meta")).json.dates[1].date;
const c = await call(admin, "POST", "/api/admin/assisted/confirm", {
  member_id: target.id, pickup_date: today, window_id: 4, trace_id: r.trace_id,
  bags: [{ size: "M", items: [{ material: "PET", count: 6 }] }, { size: "S", items: [{ material: "CARDBOARD", count: 2 }] }],
});
ok(c.status === 200 && c.json?.id, `confirm สร้างคำขอ (${c.status})`);
if (c.json?.id) {
  const d = (await call(admin, "GET", `/api/requests/${c.json.id}`)).json;
  ok(d.user_id === target.id, "คำขอเป็นของสมาชิกที่เลือก");
  ok((d.note || "").includes("แจ้งรับแทนโดย"), "note บันทึกว่าใครแจ้งแทน");
  ok(d.bags.length === 2, "มี 2 ถุงตามที่ยืนยัน");
  ok(d.est_kg > 0 && d.units === 3, `ตัวเลขคำนวณโดยระบบ (units=${d.units}, kg=${d.est_kg})`);
  ok(c.json.entered_by === "ผู้ดูแลระบบ" || typeof c.json.entered_by === "string", "ตอบกลับมีชื่อผู้แจ้งแทน");
}
done();
