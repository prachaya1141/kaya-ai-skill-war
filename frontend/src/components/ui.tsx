import type { ButtonHTMLAttributes, ReactNode } from "react";
import type { DateInfo } from "../lib/types";
import { AlertIcon, CheckIcon, CrossIcon, InfoIcon, SparkIcon } from "./icons";

export function Button({ variant = "primary", className = "", ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" | "ghost" }) {
  const v = {
    primary: "bg-emerald-600 text-white hover:bg-emerald-700",
    secondary: "bg-white text-slate-800 border border-slate-300 hover:bg-slate-50",
    danger: "bg-red-600 text-white hover:bg-red-700",
    ghost: "text-emerald-700 hover:bg-emerald-50",
  }[variant];
  return <button {...p} className={`min-h-11 px-4 py-2 rounded-xl font-medium transition disabled:opacity-50 disabled:cursor-not-allowed ${v} ${className}`} />;
}
export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl bg-white border border-slate-200 shadow-sm p-4 ${className}`}>{children}</div>;
}
const TONE_ICON = { slate: null, green: CheckIcon, amber: AlertIcon, red: CrossIcon, blue: InfoIcon, violet: SparkIcon };
/** ป้ายสถานะ: มีไอคอนตามโทนเสมอ (ไม่พึ่งสีอย่างเดียว) ปิดได้ด้วย icon={false} */
export function Badge({ children, tone = "slate", icon = true }: { children: ReactNode; tone?: "slate" | "green" | "amber" | "red" | "blue" | "violet"; icon?: boolean }) {
  const t = { slate: "bg-slate-100 text-slate-700", green: "bg-emerald-100 text-emerald-800", amber: "bg-amber-100 text-amber-800", red: "bg-red-100 text-red-800", blue: "bg-sky-100 text-sky-800", violet: "bg-violet-100 text-violet-800" }[tone];
  const Ic = icon ? TONE_ICON[tone] : null;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${t}`}>
      {Ic && <span aria-hidden className="inline-flex scale-75 -ml-1 [&>svg]:h-4 [&>svg]:w-4"><Ic /></span>}{children}
    </span>
  );
}
const FLAGS: Record<string, [string, "amber" | "red" | "blue"]> = {
  partial: ["รับบางส่วน", "amber"], mismatch: ["ของไม่ตรงที่แจ้ง", "amber"], weight_diff: ["น้ำหนักต่างจากที่แจ้ง", "amber"],
  scan_far: ["สแกนไกลจากหมุด", "red"], scan_no_gps: ["สแกนโดยไม่มี GPS", "amber"],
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
        <button key={d.date} onClick={() => onChange(d.date)}
          className={`shrink-0 rounded-xl px-3 py-2 text-sm border ${value === d.date ? "bg-emerald-600 text-white border-emerald-600" : "bg-white border-slate-300"}`}>
          <div className="font-medium">{d.label}</div><div className="text-xs opacity-80">{d.date_th}</div>
        </button>
      ))}
    </div>
  );
}
export const Loading = ({ text = "กำลังโหลด..." }: { text?: string }) => <div className="p-6 text-center text-slate-500">{text}</div>;
export const Empty = ({ text }: { text: string }) => <div className="p-6 text-center text-slate-500 border border-dashed rounded-2xl">{text}</div>;
export function ErrorBox({ error, onRetry }: { error: string; onRetry?: () => void }) {
  return (
    <div className="rounded-xl bg-red-50 border border-red-200 text-red-800 p-3 text-sm flex items-center justify-between gap-2">
      <span>{error}</span>{onRetry && <Button variant="secondary" onClick={onRetry}>ลองใหม่</Button>}
    </div>
  );
}
export function Stat({ label, value, hint }: { label: string; value: ReactNode; hint?: string }) {
  return (
    <div className="rounded-2xl bg-white border border-slate-200 p-3">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="text-xl font-semibold">{value}</div>
      {hint && <div className="text-xs text-slate-400">{hint}</div>}
    </div>
  );
}
