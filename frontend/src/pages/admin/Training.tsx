import { useState } from "react";
import Shell from "../../components/Shell";
import AiTrace from "../../components/AiTrace";
import { Badge, Button, Card, Empty, ErrorBox, Loading } from "../../components/ui";
import { api } from "../../lib/api";
import { useLoad } from "../../lib/hooks";
import type { AiSettings, TraceRow, TrainingSample } from "../../lib/types/A-flow";

const SWITCHES: [keyof AiSettings, string, string][] = [
  ["enabled", "เปิดใช้ AI", "ปิดแล้วระบบเข้าโหมดกรอกเอง"],
  ["local", "ใช้โมเดลในเครื่อง", "Ollama ในเครื่องผู้ให้บริการ"],
  ["cloud", "ใช้โมเดลบนคลาวด์", "Claude เมื่อโมเดลในเครื่องใช้ไม่ได้"],
  ["collect", "เก็บตัวอย่างที่สมาชิกยืนยัน", "เฉพาะคำขอที่สมาชิกอนุญาต"],
  ["auto_approve", "อนุมัติตัวอย่างอัตโนมัติ", "เมื่อสมาชิกยืนยันและคนขับตรวจรับแล้ว"],
  ["hints", "ส่งข้อมูลอ้างอิงให้ AI", "ราคา โรงงาน และกติกาการคัดแยก"],
];

const token = () => encodeURIComponent(sessionStorage.getItem("khaya_token") ?? "");
const notReady = (e: string | null | undefined) => !!e && /404|405|501/.test(e);
const time = (s?: string) => (s ? s.replace("T", " ").slice(11, 19) : "");

function Traces() {
  const t = useLoad<TraceRow[]>("/api/admin/ai/traces");
  const [open, setOpen] = useState<string | null>(null);
  return (
    <Card className="space-y-2">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold">บันทึกการทำงานของ AI ล่าสุด</h2>
        <Button variant="ghost" onClick={t.reload}>รีเฟรช</Button>
      </div>
      {t.loading && !t.data && <Loading />}
      {t.error && <ErrorBox error={t.error} onRetry={t.reload} />}
      {t.data?.length === 0 && <Empty text="ยังไม่มีการเรียก AI ลองวิเคราะห์รูปที่หน้าแจ้งรับของสมาชิก" />}
      {t.data?.map((r) => (
        <div key={r.trace_id} data-testid="trace-row">
          <button className="w-full text-left rounded-xl border p-3 bg-white flex items-center gap-2" onClick={() => setOpen(open === r.trace_id ? null : r.trace_id)}>
            <span className="flex-1 min-w-0">
              <span className="font-mono text-sm">{r.trace_id}</span>
              <span className="block text-xs text-slate-500">{time(r.created_at)} · {r.steps.map((s) => s.step).filter(Boolean).join(" → ")} · รวม {((r.total_ms ?? 0) / 1000).toFixed(1)} วิ</span>
            </span>
            <Badge tone={r.ok ? "green" : "amber"}>{r.ok ? "สำเร็จ" : "มีขั้นผิดพลาด"}</Badge>
          </button>
          {open === r.trace_id && <div className="mt-2"><AiTrace steps={r.steps} traceId={r.trace_id} /></div>}
        </div>
      ))}
    </Card>
  );
}

function Switches() {
  const s = useLoad<AiSettings>("/api/admin/ai-settings");
  const [err, setErr] = useState<string | null>(null);
  const [cur, setCur] = useState<AiSettings | null>(null);
  const v = cur ?? s.data;
  const save = async (patch: Partial<AiSettings>) => {
    if (!v) return;
    setErr(null);
    try { setCur(await api.put<AiSettings>("/api/admin/ai-settings", { ...v, ...patch })); }
    catch (e: any) { setErr(e.detail ?? "บันทึกไม่ได้ ลองใหม่อีกครั้ง"); }
  };
  return (
    <Card className="space-y-2">
      <h2 className="font-semibold">สวิตช์ AI</h2>
      {s.loading && !v && <Loading />}
      {s.error && <ErrorBox error={s.error} onRetry={s.reload} />}
      {err && <div className="text-sm text-red-600">{err}</div>}
      {v && SWITCHES.map(([k, label, hint]) => (
        <label key={k} className="flex items-center gap-3 py-1">
          <input type="checkbox" className="size-5" checked={!!v[k]} onChange={(e) => save({ [k]: e.target.checked })} data-testid={`sw-${k}`} />
          <span><span className="block">{label}</span><span className="block text-xs text-slate-500">{hint}</span></span>
        </label>
      ))}
      {v && (
        <label className="flex items-center gap-3 py-1">
          <select className="border rounded-lg p-1" value={v.fewshot} onChange={(e) => save({ fewshot: Number(e.target.value) })}>
            {[0, 1, 2, 3].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
          <span><span className="block">จำนวนตัวอย่างต่อ prompt</span><span className="block text-xs text-slate-500">ตัวอย่างที่คนยืนยันแล้ว ส่งให้ AI ดูก่อนตอบ</span></span>
        </label>
      )}
    </Card>
  );
}

function Samples() {
  const t = useLoad<any>("/api/admin/training");
  const [busy, setBusy] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const list: TrainingSample[] = Array.isArray(t.data) ? t.data : t.data?.items ?? t.data?.samples ?? [];
  const toggle = async (x: TrainingSample) => {
    setBusy(x.id); setErr(null);
    try { await api.post(`/api/admin/training/${x.id}`, { approved: !x.approved }); t.reload(); }
    catch (e: any) { setErr(e.detail ?? "บันทึกไม่ได้ ลองใหม่อีกครั้ง"); }
    setBusy(null);
  };
  return (
    <Card className="space-y-2">
      <h2 className="font-semibold">ตัวอย่างที่ใช้สอน AI</h2>
      <p className="text-sm text-slate-600">สอนผ่านตัวอย่างใน prompt (few-shot) ไม่ได้ปรับน้ำหนักโมเดล</p>
      {t.loading && !t.data && <Loading />}
      {notReady(t.error) && <Empty text="ส่วนนี้ยังไม่พร้อม" />}
      {t.error && !notReady(t.error) && <ErrorBox error={t.error} onRetry={t.reload} />}
      {err && <div className="text-sm text-red-600">{err}</div>}
      {t.data && list.length === 0 && <Empty text="ยังไม่มีตัวอย่าง ตัวอย่างเกิดเมื่อสมาชิกยืนยันจำนวนและคนขับตรวจรับ" />}
      {list.map((x) => (
        <div key={x.id} data-testid="sample-row" className="flex items-center gap-3 rounded-xl border p-2 bg-white">
          {x.photo_id ? <img src={`/api/photos/${x.photo_id}.jpg?token=${token()}`} alt="" className="size-14 rounded-lg object-cover" /> : <div className="size-14 rounded-lg bg-slate-100" />}
          <div className="flex-1 min-w-0 text-sm">
            <div>ตัวอย่าง #{x.id}{x.request_id ? ` · คำขอ #${x.request_id}` : ""}</div>
            <div className="flex flex-wrap gap-1 mt-0.5">
              {x.verified ? <Badge tone="green">คนยืนยันแล้ว</Badge> : <Badge>ยังไม่ยืนยัน</Badge>}
              {x.edited ? <Badge tone="blue">สมาชิกแก้ไข</Badge> : null}
              <Badge tone="slate">ใช้ไป {x.used_count ?? 0} ครั้ง</Badge>
            </div>
          </div>
          <Button variant={x.approved ? "secondary" : "primary"} disabled={busy === x.id} onClick={() => toggle(x)}>{x.approved ? "ไม่ใช้" : "ใช้"}</Button>
        </div>
      ))}
    </Card>
  );
}

export default function AdminTraining() {
  return (
    <Shell role="admin" title="AI">
      <div data-testid="page-admin-training" className="p-3 max-w-3xl mx-auto space-y-4">
        <Switches />
        <Traces />
        <Samples />
      </div>
    </Shell>
  );
}
