import { useSyncExternalStore } from "react";

const KEY = "khaya_easy_mode";
const EVT = "khaya-easy-change";
const read = () => { try { return localStorage.getItem(KEY) === "1"; } catch { return false; } };
const sub = (cb: () => void) => { window.addEventListener(EVT, cb); window.addEventListener("storage", cb); return () => { window.removeEventListener(EVT, cb); window.removeEventListener("storage", cb); }; };

/** โหมดอ่านง่าย: จำค่าใน localStorage ใช้ร่วมกันทุกหน้าสมาชิกและ AiTrace */
export function useEasy(): [boolean, (v: boolean) => void] {
  const on = useSyncExternalStore(sub, read, () => false);
  const set = (v: boolean) => { try { localStorage.setItem(KEY, v ? "1" : "0"); } catch { /* ignore */ } window.dispatchEvent(new Event(EVT)); };
  return [on, set];
}

/** ไอคอนนำหน้าสถานะ เพื่อไม่ให้ใช้สีอย่างเดียว */
export const STATUS_ICON: Record<string, string> = { pending: "⏳", confirmed: "🚚", picked: "✅", delivered: "🏁" };

const CSS = `
.easy{font-size:1.25rem;line-height:1.6;color:#0f172a}
.easy .text-xs{font-size:1.05rem}.easy .text-sm{font-size:1.15rem}.easy .text-lg{font-size:1.4rem}.easy .text-3xl{font-size:2.25rem}
.easy button,.easy select,.easy input:not([type=checkbox]):not([type=file]):not([type=radio]){min-height:56px;font-size:1.25rem}
.easy button{padding-left:1.25rem;padding-right:1.25rem;font-weight:700}
.easy input[type=checkbox]{width:1.75rem;height:1.75rem}
.easy .text-slate-400,.easy .text-slate-500,.easy .text-slate-600,.easy .text-slate-700{color:#0f172a}
.easy .text-emerald-700{color:#064e3b}.easy .text-amber-700,.easy .text-amber-800,.easy .text-amber-900{color:#451a03}
.easy .text-violet-700,.easy .text-violet-900{color:#2e1065}.easy .text-red-600{color:#7f1d1d}
.easy .border-slate-200,.easy .border-slate-300{border-color:#334155}
.easy .bg-emerald-600{background:#047857}
.easy button:focus-visible,.easy input:focus-visible,.easy select:focus-visible{outline:4px solid #1d4ed8;outline-offset:2px}
`;

export function EasyToggle() {
  const [on, set] = useEasy();
  return (
    <>
      <style>{CSS}</style>
      <label className={`flex items-center gap-3 rounded-2xl border p-3 bg-white ${on ? "border-slate-700" : "border-slate-200"}`} data-testid="easy-toggle">
        <input type="checkbox" role="switch" checked={on} onChange={(e) => set(e.target.checked)} className="size-5" />
        <span className="flex-1">
          <span className="block font-medium">โหมดอ่านง่าย</span>
          <span className="block text-xs text-slate-500">{on ? "เปิดอยู่: ตัวอักษรและปุ่มใหญ่ขึ้น" : "ตัวอักษรใหญ่ ปุ่มใหญ่ สีชัด"}</span>
        </span>
        <span className="font-semibold text-sm">{on ? "เปิด" : "ปิด"}</span>
      </label>
    </>
  );
}
