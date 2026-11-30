// เปิดทุกหน้าด้วย ?as= ตรวจ data-testid และ JS error เท่านั้น
import fs from "node:fs";
import puppeteer from "puppeteer-core";

function appPort() {
  try { const m = fs.readFileSync(new URL("../.env", import.meta.url), "utf8").match(/^APP_PORT=(\d+)/m); if (m) return m[1]; } catch {}
  return "8088";
}
let BASE = process.env.BASE || `http://localhost:${appPort()}`;
try { const lib = await import("./lib.mjs"); if (lib.BASE) BASE = lib.BASE; } catch {}

const CHROME = [process.env.CHROME_PATH,
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/usr/bin/google-chrome", "/usr/bin/chromium"].find((p) => p && fs.existsSync(p));
if (!CHROME) { console.error("ไม่พบ Chrome ตั้ง CHROME_PATH ชี้ไปที่ chrome.exe"); process.exit(1); }

const PAGES = [
  ["/login", null, "page-login"],
  ["/member", "member01", "page-member-home"], ["/member/new", "member01", "page-member-new"],
  ["/member/requests/1", "member01", "page-member-request"],
  ["/driver", "driver1", "page-driver-route"], ["/driver/stop/1", "driver1", "page-driver-stop"],
  ["/driver/nav/1", "driver1", "page-driver-nav"], ["/driver/deliver", "driver1", "page-driver-deliver"],
  ["/driver/drop/1", "driver1", "page-driver-dropoff"], ["/driver/nav-drop/1", "driver1", "page-driver-nav-drop"],
  ["/partner", "partner1", "page-partner-home"],
  ["/admin", "admin", "page-admin-overview"], ["/admin/dispatch", "admin", "page-admin-dispatch"],
  ["/admin/log", "admin", "page-admin-log"], ["/admin/partners", "admin", "page-admin-partners"],
  ["/admin/settings", "admin", "page-admin-settings"], ["/admin/training", "admin", "page-admin-training"],
  ["/admin/demo", "admin", "page-admin-demo"], ["/admin/impact", "admin", "page-admin-impact"],
  ["/prices", "admin", "page-prices"],
];

const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox"] });
let fail = 0;
for (const [path, as, tid] of PAGES) {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource|ERR_|tile\.openstreetmap/.test(m.text())) errors.push(m.text()); });
  let ok = false;
  try {
    await page.goto(`${BASE}${path}${as ? `?as=${as}` : ""}`, { waitUntil: "domcontentloaded", timeout: 15000 });
    await page.waitForSelector(`[data-testid="${tid}"]`, { timeout: 8000 });
    ok = true;
  } catch {}
  const pass = ok && errors.length === 0;
  if (!pass) fail++;
  console.log(`${pass ? "ผ่าน" : "ไม่ผ่าน"}  ${path}${ok ? "" : "  (ไม่พบ " + tid + ")"}${errors.length ? "  JS error: " + errors[0] : ""}`);
  await page.close();
}

// เดินเอง: คนขับเปิดงาน → พิมพ์รหัส 6 ตัว → ตรวจรับ → picked (ข้ามได้ถ้าเรียก API ไม่ได้)
try {
  const { login, call } = await import("./lib.mjs");
  const member = await login("member01"), driver = await login("driver1");
  const meta = (await call(member, "GET", "/api/meta")).json;
  const win = meta.windows[meta.windows.length - 1].id;
  const r = (await call(member, "POST", "/api/requests", {
    pickup_date: meta.dates[0].date, window_id: win, lat: 13.8, lng: 100.55, address: "ทดสอบ smoke",
    bags: [{ letter: "A", size: "S", items: [{ material: "PET", count: 3 }] }],
  })).json;
  const code6 = (await call(member, "GET", `/api/requests/${r.id}`)).json.code6;
  await new Promise((x) => setTimeout(x, 4000));
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  let walk = false;
  try {
    await page.goto(`${BASE}/driver/stop/${r.id}?as=driver1`, { waitUntil: "domcontentloaded", timeout: 15000 });
    await page.waitForSelector('[data-testid="qr-confirm"]', { timeout: 8000 });
    await page.type('input[aria-label="รหัสยืนยัน"]', code6);
    await page.evaluate(() => [...document.querySelectorAll('[data-testid="qr-confirm"] button')].find((b) => b.textContent === "ยืนยัน")?.click());
    await page.waitForSelector('input[type="number"]', { timeout: 8000 });
    await page.type('input[type="number"]', "2.5");
    await page.evaluate(() => [...document.querySelectorAll("button")].find((b) => b.textContent === "ยืนยันรับของ")?.click());
    for (let i = 0; i < 20 && !walk; i++) {
      await new Promise((x) => setTimeout(x, 400));
      walk = (await call(driver, "GET", `/api/driver/stops/${r.id}`)).json.status === "picked";
    }
  } catch {}
  const pass = walk && errors.length === 0;
  if (!pass) fail++;
  console.log(`${pass ? "ผ่าน" : "ไม่ผ่าน"}  เดินเอง คนขับ: เปิดงาน → รหัส 6 ตัว → ตรวจรับ → picked${errors.length ? "  JS error: " + errors[0] : ""}`);
  await page.close();
} catch (e) { fail++; console.log("ไม่ผ่าน  เดินเองคนขับ: " + e.message); }
await browser.close();
console.log(fail ? `ไม่ผ่าน ${fail} หน้า` : "ผ่านทุกหน้า");
process.exit(fail ? 1 : 0);
