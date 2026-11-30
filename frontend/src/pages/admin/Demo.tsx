import { useState } from "react";
import Shell from "../../components/Shell";
import { Button, Card, Badge, DemoBadge, ErrorBox, Loading } from "../../components/ui";
import { CheckIcon } from "../../components/icons";
import { api, ApiError } from "../../lib/api";
import type { DemoPrepare } from "../../lib/types/B-route";

const XIcon = () => (
  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
    <path d="M6 6l12 12M18 6L6 18" />
  </svg>
);

export default function AdminDemo() {
  const [res, setRes] = useState<DemoPrepare | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const run = async () => {
    setBusy(true); setErr("");
    try { setRes(await api.post<DemoPrepare>("/api/admin/demo/prepare")); }
    catch (e) { setErr(e instanceof ApiError ? e.detail : "เตรียมเดโมไม่สำเร็จ ลองกดอีกครั้ง"); }
    finally { setBusy(false); }
  };

  return (
    <Shell role="admin" title="เตรียมเดโม">
      <div data-testid="page-admin-demo" className="p-4 space-y-4 max-w-3xl">
        <Card>
          <div className="flex flex-wrap items-center gap-3 justify-between">
            <div className="text-slate-700 text-sm">
              รีเซ็ตข้อมูลตัวอย่าง ตรวจ AI จริง แผนวันนี้ บัญชีเดโม และการเงิน ทีละขั้น ใช้เวลาหลายวินาที กดซ้ำได้
              <div className="mt-1"><DemoBadge /> <span className="text-xs text-slate-500">สถานะ "ระหว่างวัน" ของวันนี้เป็นข้อมูลสาธิต ไม่ใช่ผลลัพธ์จริง</span></div>
            </div>
            <Button onClick={run} disabled={busy} aria-label="เตรียมเดโม">{busy ? "กำลังเตรียม..." : res ? "เตรียมเดโมอีกครั้ง" : "เตรียมเดโม"}</Button>
          </div>
        </Card>

        {busy && <Loading text="กำลังเตรียมเดโม: รีเซ็ตข้อมูล จัดเส้นทาง และอุ่นโมเดล AI..." />}
        {err && <ErrorBox error={err} onRetry={run} />}

        {res && !busy && (
          <>
            <Card>
              <div className="flex items-center justify-between mb-3">
                <div className="font-semibold text-slate-800">ผลการตรวจ</div>
                {res.ok ? <Badge tone="green">พร้อมเดโม</Badge> : <Badge tone="red">ยังไม่พร้อม ดูวิธีแก้</Badge>}
              </div>
              <ul className="space-y-3" data-testid="demo-steps">
                {res.steps.map((s) => (
                  <li key={s.key} className="flex gap-3">
                    <span className={`mt-0.5 shrink-0 rounded-full p-1 ${s.ok ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}`}
                      aria-label={s.ok ? "ผ่าน" : "ไม่ผ่าน"}>
                      {s.ok ? <CheckIcon /> : <XIcon />}
                    </span>
                    <div className="min-w-0">
                      <div className="font-medium text-slate-800">{s.label} <span className="text-xs text-slate-400">{(s.ms / 1000).toFixed(1)} วิ</span></div>
                      <div className="text-sm text-slate-600 break-words">{s.detail}</div>
                      {!s.ok && s.fix && <div className="text-sm text-red-700 mt-0.5">วิธีแก้: {s.fix}</div>}
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
            <Card>
              <div className="font-semibold text-slate-800 mb-2">เปิดแต่ละบทบาท (แท็บใหม่)</div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {res.links.map((l) => (
                  <a key={l.username} href={l.url} target="_blank" rel="noreferrer"
                    className="min-h-11 flex items-center justify-between rounded-xl border border-slate-300 px-3 py-2 hover:bg-slate-50">
                    <span className="text-slate-800">{l.label}</span><span className="text-xs text-slate-500">{l.username}</span>
                  </a>
                ))}
              </div>
            </Card>
          </>
        )}
      </div>
    </Shell>
  );
}
