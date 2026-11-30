import type { ButtonHTMLAttributes, ReactNode } from "react";
import type { DateInfo } from "../lib/types";
import { dayParts } from "../lib/format";
import { AlertIcon, CheckIcon, CrossIcon, InfoIcon, SparkIcon } from "./icons";

export function Button({ variant = "primary", className = "", ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" | "ghost" }) {
  const v = {
    primary: "bg-emerald-700 text-white shadow-sm hover:bg-emerald-800 active:bg-emerald-900",
    secondary: "bg-white text-slate-800 border border-slate-300 shadow-sm hover:bg-slate-50 hover:border-slate-400 active:bg-slate-100",
    danger: "bg-red-600 text-white shadow-sm hover:bg-red-700 active:bg-red-800",
    ghost: "text-emerald-800 hover:bg-emerald-50 active:bg-emerald-100",
  }[variant];
  return <button {...p} className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 py-2 font-medium transition-colors duration-150 ease-out active:translate-y-px disabled:opacity-50 disabled:cursor-not-allowed disabled:active:translate-y-0 ${v} ${className}`} />;
}
export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl bg-white text-slate-900 border border-slate-200/80 shadow-card p-4 ${className}`}>{children}</div>;
}
const TONE_ICON = { slate: null, green: CheckIcon, amber: AlertIcon, red: CrossIcon, blue: InfoIcon, violet: SparkIcon };
/** ป้ายสถานะ: มีไอคอนตามโทนเสมอ (ไม่พึ่งสีอย่างเดียว) ปิดได้ด้วย icon={false} */
export function Badge({ children, tone = "slate", icon = true }: { children: ReactNode; tone?: "slate" | "green" | "amber" | "red" | "blue" | "violet"; icon?: boolean }) {
  const t = { slate: "bg-slate-100 text-slate-700", green: "bg-emerald-100 text-emerald-800", amber: "bg-amber-100 text-amber-800", red: "bg-red-100 text-red-800", blue: "bg-sky-100 text-sky-800", violet: "bg-violet-100 text-violet-800" }[tone];
  const Ic = icon ? TONE_ICON[tone] : null;
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium leading-5 ${t}`}>
      {Ic && <span aria-hidden className="inline-flex [&>svg]:h-4 [&>svg]:w-4"><Ic /></span>}{children}
    </span>
  );
}
const FLAGS: Record<string, [string, "amber" | "red" | "blue"]> = {
  partial: ["รับบางส่วน", "amber"], mismatch: ["ของไม่ตรงที่แจ้ง", "amber"], weight_diff: ["น้ำหนักต่างจากที่แจ้ง", "amber"],
  scan_far: ["สแกนไกลจากหมุด", "red"], scan_no_gps: ["สแกนโดยไม่มี GPS", "amber"],
  below_min: ["ต่ำกว่าขั้นต่ำ", "amber"], mixed: ["วัสดุปนกัน", "amber"],
};
/** ธงของคำขอ/ใบส่งของ: ไอคอน + ข้อความเสมอ (รหัสธงที่ไม่รู้จักแสดงเป็นข้อความรหัสนั้น) */
export function FlagBadge({ flag }: { flag: string }) {
  const [t, tone] = FLAGS[flag] ?? [flag, "amber" as const];
  return <Badge tone={tone}>ธง: {t}</Badge>;
}
export type AiSource = "ai" | "ai_local" | "mock" | "rules" | "manual";
const AI_LABEL: Record<AiSource, [string, "violet" | "amber" | "slate" | "blue" | "green"]> = {
  ai: ["ผลจาก AI", "violet"], ai_local: ["ผลจาก AI ในเครื่อง", "violet"],
  mock: ["ผลจำลอง (ทดสอบ)", "amber"], rules: ["ตัวแปลงแบบกฎ", "blue"], manual: ["กรอกเอง", "slate"],
};
export function AiBadge({ source }: { source: AiSource }) {
  const [t, tone] = AI_LABEL[source] ?? AI_LABEL.manual;
  return <Badge tone={tone}>{t}</Badge>;
}
export function DemoBadge() { return <Badge tone="amber">ข้อมูลสาธิต</Badge>; }
export function DateTabs({ dates, value, onChange }: { dates: DateInfo[]; value: string; onChange: (d: string) => void }) {
  return (
    <div className="flex gap-2 overflow-x-auto pb-1">
      {dates.map((d) => (
        <button key={d.date} type="button" aria-pressed={value === d.date} onClick={() => onChange(d.date)}
          className={`shrink-0 min-w-[4.5rem] rounded-xl px-3 py-2 text-left text-sm border transition-colors duration-150 ease-out ${value === d.date ? "bg-emerald-700 text-white border-emerald-700 shadow-sm" : "bg-white text-slate-800 border-slate-300 hover:border-slate-400 hover:bg-slate-50"}`}>
          <div className="font-medium">{dayParts(d.label, d.date_th)[0]}</div><div className="text-xs opacity-80">{dayParts(d.label, d.date_th)[1]}</div>
        </button>
      ))}
    </div>
  );
}
export const Loading = ({ text = "กำลังโหลด..." }: { text?: string }) => <div role="status" className="flex items-center justify-center gap-2 p-6 text-slate-500"><span aria-hidden className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-emerald-600" />{text}</div>;
export const Empty = ({ text }: { text: string }) => <div className="rounded-2xl border border-dashed border-slate-300 bg-white/60 p-6 text-center text-slate-600">{text}</div>;
export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="rounded-xl bg-red-50 border border-red-200 text-red-900 p-3 text-sm flex items-center justify-between gap-3">
      <span>{error}</span>{onRetry && <Button variant="secondary" onClick={onRetry}>ลองใหม่</Button>}
    </div>
  );
}
export function Stat({ label, value, hint }: { label: string; value: ReactNode; hint?: string }) {
  return (
    <div className="rounded-2xl bg-white text-slate-900 border border-slate-200/80 shadow-card p-3">
      <div className="text-xs font-medium text-slate-600">{label}</div>
      <div className="num mt-0.5 text-2xl font-semibold tracking-tight text-slate-900">{value}</div>
      {hint && <div className="text-xs text-slate-500">{hint}</div>}
    </div>
  );
}
