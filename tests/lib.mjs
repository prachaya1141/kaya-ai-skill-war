// ตัวช่วยกลางของสคริปต์ทดสอบ: BASE มาจาก env BASE หรือพอร์ต APP_PORT ใน .env ของ worktree
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

function portFromEnv() {
  try {
    const f = join(dirname(fileURLToPath(import.meta.url)), "..", ".env");
    const m = readFileSync(f, "utf8").match(/^APP_PORT=(\d+)/m);
    if (m) return m[1];
  } catch {}
  return "8088";
}

export const BASE = process.env.BASE || `http://localhost:${portFromEnv()}`;

export async function call(token, method, path, body) {
  const t0 = Date.now();
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  let json = null;
  try { json = await res.json(); } catch {}
  return { status: res.status, json, ms: Date.now() - t0 };
}

export async function login(username) {
  const r = await call(null, "POST", "/api/login", { username, password: "demo1234" });
  if (r.status !== 200) throw new Error(`login ${username} ไม่สำเร็จ (${r.status})`);
  return r.json.token;
}

let pass = 0, fail = 0;
export function ok(cond, msg) {
  if (cond) { pass++; console.log(`  ผ่าน  ${msg}`); }
  else { fail++; console.log(`  ไม่ผ่าน  ${msg}`); }
}

export function done() {
  console.log(`\nสรุป: ผ่าน ${pass} ไม่ผ่าน ${fail}`);
  process.exit(fail ? 1 : 0);
}
