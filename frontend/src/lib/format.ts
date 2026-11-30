export const baht = (n: number | null | undefined) =>
  `฿${(n ?? 0).toLocaleString("th-TH", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
export const kg = (n: number | null | undefined) =>
  `${(n ?? 0).toLocaleString("th-TH", { maximumFractionDigits: Math.abs(n ?? 0) < 1 ? 2 : 1 })} กก.`;
const MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."];
const DAYS = ["อา.", "จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส."];
export function dateTh(d: string) {
  const [y, m, day] = d.split("-").map(Number);
  if (!y) return d;
  const dt = new Date(y, m - 1, day);
  return `${DAYS[dt.getDay()]} ${day} ${MONTHS[m - 1]}`;
}
const WINDOWS: Record<string, string> = {
  "1": "09:00–11:00", "2": "11:00–13:00", "3": "13:00–15:00", "4": "15:00–17:00",
  W1: "09:00–11:00", W2: "11:00–13:00", W3: "13:00–15:00", W4: "15:00–17:00",
};
export const windowLabel = (id: string | number) => WINDOWS[String(id)] ?? String(id);
/** ปุ่มวัน: บรรทัดบนเป็นชื่อวันแบบคนพูด (วันนี้ พรุ่งนี้ วันพุธ) บรรทัดล่างเป็นวันที่ไม่มีปี */
const DAY_FULL: Record<string, string> = { "อา.": "วันอาทิตย์", "จ.": "วันจันทร์", "อ.": "วันอังคาร", "พ.": "วันพุธ", "พฤ.": "วันพฤหัสบดี", "ศ.": "วันศุกร์", "ส.": "วันเสาร์" };
export function dayParts(label: string, dateTh: string): [string, string] {
  const head = label.replace(dateTh, "").trim();
  const short = dateTh.replace(/\s*\d{4}$/, "");
  return [DAY_FULL[head] ?? head ?? "", short];
}
