import { useMemo, useState } from "react";
import Shell from "../../components/Shell";
import MapView from "../../components/MapView";
import type { MapMarker, MapLine } from "../../components/MapView";
import { Badge, Button, Card, DateTabs, DemoBadge, AiBadge, Empty, ErrorBox, Loading, Stat } from "../../components/ui";
import { api } from "../../lib/api";
import { useLive, useLoad } from "../../lib/hooks";
import { kg } from "../../lib/format";
import AiTrace from "../../components/AiTrace";
import FinanceCard from "../../components/FinanceCard";
import type { Meta } from "../../lib/types";
import type { CommandProposal, CommandProposal2, Dashboard } from "../../lib/types/B-dash";

export default function AdminDispatch() {
  const meta = useLoad<Meta>("/api/meta");
  const [date, setDate] = useState<string>("");
  const d = date || meta.data?.today || "";
  const dash = useLoad<Dashboard>(d ? `/api/admin/dashboard?date=${d}` : null);
  const [focus, setFocus] = useState<string | number | undefined>();
  const [text, setText] = useState("");
  const [prop, setProp] = useState<(CommandProposal & CommandProposal2) | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useLive(["plan_updated", "request_created", "data_changed"], () => dash.reload());

  const run = async (fn: () => Promise<unknown>, ok?: string) => {
    setBusy(true); setErr(null); setMsg(null);
    try { await fn(); if (ok) setMsg(ok); dash.reload(); } catch (e: any) { setErr(e.detail ?? String(e)); }
    setBusy(false);
  };

  const D = dash.data;
  const { markers, lines } = useMemo(() => {
    const mk: MapMarker[] = [], ln: MapLine[] = [];
    if (!D) return { markers: mk, lines: ln };
    const color = (vid: number | null) => D.vehicles.find((v) => v.id === vid)?.color ?? "#059669";
    for (const r of D.requests) {
      if (r.lat == null || r.lng == null) continue;
      mk.push({ id: `r${r.id}`, lat: r.lat, lng: r.lng, color: r.vehicle_id == null ? "#94a3b8" : color(r.vehicle_id),
        label: r.seq != null ? String(r.seq) : "•",
        popup: `#${r.id} ${r.member} · ${r.window} · ${r.bags} ถุง · ${r.vehicle_name ?? "ยังไม่จัดรถ"}${r.eta ? " · ถึง " + r.eta : ""}` });
    }
    for (const f of D.factory_pins)
      mk.push({ id: `f${f.partner_id}-${f.vehicle_id}`, lat: f.lat, lng: f.lng, color: "#334155", label: "🏭",
        popup: `${f.name} · ถึง ${f.eta ?? "-"} · ${kg(f.kg)}` });
    for (const l of D.lines) ln.push({ points: l.points, color: l.color, dashed: l.dashed });
    return { markers: mk, lines: ln };
  }, [D]);

  const latest = D?.requests.length ? [...D.requests].sort((a, b) => b.id - a.id)[0] : null;
  const nStops = D?.summary.stops ?? 0;

  return (
    <Shell role="admin" title="แดชบอร์ดจัดรถ">
      <div data-testid="page-admin-dispatch" className="space-y-4">
        {meta.data && <DateTabs dates={meta.data.dates} value={d} onChange={setDate} />}
        {dash.error && <ErrorBox error={dash.error} onRetry={dash.reload} />}
        {err && <ErrorBox error={err} />}
        {msg && <div className="rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 p-3 text-sm">{msg}</div>}
        {!D && dash.loading && <Loading />}
        {D && (<>
          {!D.has_plan && <Empty text={"ยังไม่มีแผน กดปุ่ม “จัดเส้นทางใหม่” เพื่อสร้างแผนของวันนี้"} />}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <Stat label="จุดรับ" value={D.summary.stops} />
            <Stat label="รถที่ใช้" value={`${D.summary.vehicles_used}/${D.summary.vehicles_active}`} />
            <Stat label="ระยะรวม" value={`${D.summary.km} กม.`} hint={D.summary.baseline_km ? `เดิม ${D.summary.baseline_km} กม.` : undefined} />
            <Stat label="สั้นลง" value={D.summary.saved_pct != null ? `${D.summary.saved_pct}%` : "-"} />
          </div>
          <div className={`rounded-2xl border p-3 text-sm ${D.checks.ok ? "bg-emerald-50 border-emerald-200 text-emerald-900" : "bg-red-50 border-red-300 text-red-900"}`}>
            <div className="font-medium">{D.checks.ok ? "ตรวจแผนผ่าน" : "แผนมีปัญหา"}</div>
            {D.checks.problems.map((p, i) => <div key={i}>• {p}</div>)}
            {D.checks.notes.map((p, i) => <div key={i} className="text-slate-600">· {p}</div>)}
            {D.dropped.length > 0 && <div>จัดไม่ลง {D.dropped.length} จุด: {D.dropped.map((x) => `#${x.id} ${x.reason}`).join(", ")}</div>}
          </div>
          <Card>
            <div className="flex items-center justify-between mb-2 gap-2 flex-wrap">
              <div className="font-medium">แผนที่ · {nStops} จุด · {D.summary.vehicles_used} เส้นทาง</div>
              <div className="flex gap-2">
                <Button variant="secondary" disabled={!latest} onClick={() => latest && setFocus(`r${latest.id}`)}>คำขอล่าสุด</Button>
                <Button disabled={busy} onClick={() => run(() => api.post(`/api/admin/replan?date=${d}`), "จัดเส้นทางใหม่แล้ว")}>จัดเส้นทางใหม่</Button>
              </div>
            </div>
            <MapView markers={markers} lines={lines} focusId={focus} height={380} />
            <div className="text-xs text-slate-500 mt-1">เส้นทึบ = ช่วงรับ · เส้นประ = ช่วงส่งโรงงาน</div>
          </Card>
          <Card>
            <div className="font-medium mb-2">สั่งงานด้วยข้อความ</div>
            <div className="flex gap-2">
              <input className="flex-1 border border-slate-300 rounded-xl px-3 min-h-11" value={text} placeholder='เช่น "รถคันที่ 2 เสีย"'
                onChange={(e) => setText(e.target.value)} />
              <Button disabled={busy || !text.trim()} onClick={() => run(async () => setProp(await api.post<CommandProposal & CommandProposal2>("/api/admin/command", { text, date: d })))}>ส่งคำสั่ง</Button>
            </div>
            {prop && (
              <div className="mt-3 rounded-xl bg-slate-50 border p-3 text-sm space-y-2">
                <div>
                  <span className="font-medium">ข้อเสนอ (ยังไม่ได้ทำ): </span>{prop.explanation}{" "}
                  <AiBadge source={((prop.explanation_mode ?? prop.mode) as any)} />
                </div>
                {prop.action !== "unknown" && (
                  <div className="flex gap-2">
                    <Button disabled={busy} onClick={() => run(async () => {
                      await api.post("/api/admin/command/confirm", { action: prop.action, vehicle_id: prop.vehicle_id, reason: prop.reason, mode: prop.mode, trace_id: prop.trace_id, text, date: d }); setProp(null); setText("");
                    }, "ดำเนินการตามคำสั่งแล้ว")}>ยืนยัน</Button>
                    <Button variant="secondary" onClick={() => setProp(null)}>ยกเลิก</Button>
                  </div>
                )}
                <AiTrace traceId={prop.trace_id} steps={prop.steps as any} title="AI ทำงานอย่างไร (สั่งงาน)" />
              </div>
            )}
          </Card>
          <FinanceCard date={d} />
          <Card>
            <div className="font-medium mb-2">รถ</div>
            <div className="space-y-2">
              {D.vehicles.map((v) => (
                <label key={v.id} className="flex items-center justify-between gap-2 min-h-11">
                  <span><span className="inline-block w-3 h-3 rounded-full mr-2" style={{ background: v.color }} />{v.name} {v.plate && <span className="text-slate-500 text-sm">{v.plate}</span>}
                    {!v.active && v.inactive_reason && <span className="text-red-600 text-sm"> · {v.inactive_reason}</span>}</span>
                  <input type="checkbox" className="w-6 h-6" checked={v.active} disabled={busy} aria-label={`เปิด/ปิด ${v.name}`}
                    onChange={(e) => run(() => api.post(`/api/admin/vehicles/${v.id}?date=${d}`, { active: e.target.checked, reason: e.target.checked ? "" : "ผู้ดูแลปิดรถ" }),
                      e.target.checked ? `เปิด ${v.name} แล้ว` : `ปิด ${v.name} แล้ว`)} />
                </label>
              ))}
            </div>
          </Card>
          <Card>
            <div className="font-medium mb-2">กรณีต้องตรวจ</div>
            {D.review.length === 0 ? <div className="text-sm text-slate-500">ไม่มีกรณีที่ต้องตรวจในวันนี้</div> :
              D.review.map((r) => <div key={r.request_id} className="text-sm">#{r.request_id} {r.member}: {r.flags.join(", ")}</div>)}
          </Card>
          <Card className="overflow-x-auto">
            <div className="font-medium mb-2">คำขอทั้งหมด ({D.requests.length})</div>
            <table className="w-full text-sm">
              <thead><tr className="text-left text-slate-500"><th>นัดรับ</th><th>สมาชิก</th><th>ถุง</th><th>กก.</th><th>รถ/ลำดับ</th><th>สถานะ</th></tr></thead>
              <tbody>
                {D.requests.map((r) => (
                  <tr key={r.id} className="border-t cursor-pointer hover:bg-slate-50" onClick={() => setFocus(`r${r.id}`)}>
                    <td className="py-2">{r.window}</td>
                    <td>{r.member} {r.is_demo && <DemoBadge />}</td>
                    <td>{r.bags}</td><td>{r.kg != null ? kg(r.kg) : "-"}</td>
                    <td>{r.vehicle_name ? `${r.vehicle_name} / ${r.seq ?? "-"}` : "-"}</td>
                    <td><Badge tone={r.status === "pending" ? "amber" : "green"}>{r.status_th}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {D.requests.length === 0 && <Empty text="ยังไม่มีคำขอในวันนี้" />}
          </Card>
        </>)}
      </div>
    </Shell>
  );
}
