import { useState } from "react";
import { useLoad, useLive } from "../lib/hooks";
import type { TraceStep } from "../lib/types/A-flow";
import { Badge } from "./ui";
import { useEasy } from "../pages/member/easy";

const STEPS = [
  { id: "classify", n: 1, title: "อ่านรูป", sub: "classify · นับถุงและวัสดุ" },
  { id: "retrieve", n: 2, title: "ค้นข้อมูล", sub: "retrieve · ราคา โรงงาน ตัวอย่างที่คนยืนยัน" },
  { id: "generate", n: 3, title: "เขียนคำแนะนำ", sub: "generate · ใช้ตัวเลขที่ระบบคำนวณ" },
];
const ORDER = ["classify", "retrieve", "generate"];

interface Props {
  traceId?: string | null;
  steps?: TraceStep[];
  /** ขั้นที่กำลังทำอยู่ (classify|retrieve|generate) ระหว่างรอผล */
  activeStep?: string | null;
  /** กำลังทำงานอยู่ (แสดงวงหมุนที่ขั้นปัจจุบัน) */
  running?: boolean;
  /** ฟัง SSE ai_job ของงานนี้เพื่อรู้ว่าทำขั้นไหนอยู่ */
  jobId?: string | null;
  title?: string;
}

const ms = (s?: TraceStep) => s?.ms ?? s?.duration_ms ?? null;
const fmtMs = (v: number | null) => (v == null ? "" : v >= 1000 ? `${(v / 1000).toFixed(1)} วิ` : `${Math.round(v)} มิลลิวินาที`);

export default function AiTrace({ traceId, steps, activeStep, running, jobId, title = "AI ทำงานอย่างไร" }: Props) {
  const loaded = useLoad<unknown>(!steps && traceId ? `/api/ai/traces/${traceId}` : null);
  const [easy] = useEasy();
  const [liveStep, setLiveStep] = useState<string | null>(null);
  useLive(jobId ? ["ai_job"] : [], (d) => { if (d?.job === jobId && d.step) setLiveStep(d.step); });

  let list: TraceStep[] = steps ?? [];
  if (!steps && loaded.data) {
    const d: any = loaded.data;
    list = Array.isArray(d) ? d : d.steps ?? d.calls ?? [];
  }
  const by = new Map(list.map((s) => [s.step, s]));
  const cur = running ? (activeStep ?? liveStep) : null;
  const curIdx = cur ? ORDER.indexOf(cur) : -1;

  return (
    <div data-testid="ai-trace" className={`${easy ? "easy " : ""}rounded-2xl border border-violet-200 bg-violet-50/60 p-4`}>
      <div className="flex items-center justify-between mb-3">
        <div className="font-semibold text-violet-900">{title}</div>
        <Badge tone="violet">3 ขั้นตอน</Badge>
      </div>
      {loaded.loading && <div className="text-sm text-slate-500">กำลังโหลดขั้นตอนของ AI...</div>}
      {loaded.error && <div className="text-sm text-amber-700">โหลดขั้นตอนของ AI ไม่ได้ ({loaded.error})</div>}
      <ol className="space-y-2">
        {STEPS.map((s, i) => {
          const r = by.get(s.id);
          const done = !!r && !(curIdx >= 0 && i >= curIdx);
          const active = !done && running && (curIdx === i || (curIdx < 0 && i === 0));
          const failed = r && (r.ok === 0 || r.ok === false);
          return (
            <li key={s.id} data-step={s.id} data-state={done ? "done" : active ? "running" : "wait"}
              className={`flex gap-3 rounded-xl border p-3 bg-white ${active ? "border-violet-400 shadow" : "border-slate-200"} ${!done && !active ? "opacity-60" : ""}`}>
              <div className={`shrink-0 size-8 rounded-full grid place-items-center text-sm font-bold text-white ${failed ? "bg-amber-500" : done ? "bg-violet-600" : active ? "bg-violet-400 animate-pulse" : "bg-slate-300"}`}>
                {done ? (failed ? "!" : "✓") : s.n}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-x-2">
                  <span className="font-medium">{s.title}</span>
                  {easy && <span className="text-sm font-semibold">{failed ? "⚠ ผิดพลาด" : done ? "✓ เสร็จแล้ว" : active ? "⏳ กำลังทำ" : "รอคิว"}</span>}
                  {!easy && <span className="text-xs text-slate-500">{s.sub}</span>}
                </div>
                {active && <div className="text-sm text-violet-700">กำลังทำขั้นนี้...</div>}
                {done && (
                  <div className="text-sm text-slate-700">
                    {r?.summary && <div>{r.summary}</div>}
                    {r?.error && <div className="text-amber-700">{r.error}</div>}
                    <div className="text-xs text-slate-500 mt-0.5">
                      {s.id === "retrieve" && (!r?.model || r.provider === "db") ? "ฐานข้อมูลของระบบ" : r?.model ? `โมเดล ${r.model}` : "ไม่ได้เรียกโมเดล"}
                      {ms(r) != null && ` · ${fmtMs(ms(r))}`}
                    </div>
                  </div>
                )}
              </div>
            </li>
          );
        })}
      </ol>
      <p className="mt-3 text-xs text-slate-500">{easy ? "AI แค่ช่วยเสนอ คุณเป็นคนยืนยันเลขเอง น้ำหนักและราคาระบบคิดให้" : "AI เสนอเท่านั้น คุณเป็นผู้ยืนยันจำนวนเสมอ น้ำหนักและราคาคำนวณโดยระบบ ไม่ใช่ AI"}</p>
    </div>
  );
}
