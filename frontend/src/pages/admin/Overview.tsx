import { useState } from "react";
import { Link } from "react-router-dom";
import Shell from "../../components/Shell";
import FinanceCard from "../../components/FinanceCard";
import { Badge, Card, DemoBadge, ErrorBox, FlagBadge, Loading, Stat } from "../../components/ui";
import { useLive, useLoad } from "../../lib/hooks";
import type { Meta } from "../../lib/types";
import type { AiStatus, Dashboard, Finance } from "../../lib/types/B-dash";

export default function AdminOverview() {
  const meta = useLoad<Meta>("/api/meta");
  const d = meta.data?.today ?? "";
  const dash = useLoad<Dashboard>(d ? `/api/admin/dashboard?date=${d}` : null, [d]);
  const fin = useLoad<Finance>(d ? `/api/admin/finance?date=${d}` : null, [d]);
  const ai = useLoad<AiStatus>("/api/ai/status");
  const [, tick] = useState(0);
  useLive(["plan_updated", "request_created", "request_updated", "data_changed"], () => { dash.reload(); fin.reload(); tick((n) => n + 1); });

  const D = dash.data;
  const demo = !!D?.requests.some((r) => r.is_demo);
  const flaggedReq = D?.requests.filter((r) => r.flags.length) ?? [];
  const flaggedDrop = fin.data?.dropoffs.filter((x) => x.flags.length) ?? [];
  const offVeh = D?.vehicles.filter((v) => !v.active) ?? [];
  const nothing = !flaggedReq.length && !flaggedDrop.length && !offVeh.length;

  return (
    <Shell role="admin" title="ภาพรวม">
      <div data-testid="page-admin-overview" className="space-y-4">
        {dash.error && <ErrorBox error={dash.error} onRetry={dash.reload} />}
        {!D && dash.loading && <Loading />}
        {D && (
          <>
            <div className="flex items-center gap-2 text-sm text-slate-300">วันนี้ {d} {demo && <DemoBadge />}</div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <Stat label="คำขอวันนี้" value={D.requests.length} />
              <Stat label="จุดรับ" value={D.summary.stops} />
              <Stat label="รถที่ใช้" value={`${D.summary.vehicles_used}/${D.summary.vehicles_active}`} />
              <Stat label="ระยะรวม" value={`${D.summary.km} กม.`} />
            </div>
          </>
        )}
        <FinanceCard date={d} />
        <Card>
          <div className="font-medium mb-1">สถานะ AI</div>
          {ai.data ? (
            ai.data.ok ? (
              <div className="text-sm">พร้อมใช้ <Badge tone="green">{ai.data.provider === "ollama" ? "AI ในเครื่อง" : ai.data.provider}</Badge> {ai.data.model}</div>
            ) : (
              <div className="text-sm text-amber-800">ใช้ AI ไม่ได้: {ai.data.problem || "ปิดอยู่"} {ai.data.fix && <span>· วิธีแก้: {ai.data.fix}</span>}</div>
            )
          ) : ai.error ? <div className="text-sm text-red-700">{ai.error}</div> : <Loading />}
        </Card>
        <Card>
          <div className="font-medium mb-2">รายการที่ต้องดูแล</div>
          {nothing && <div className="text-sm text-slate-500">ไม่มีรายการที่ต้องดูแลตอนนี้</div>}
          <ul className="text-sm space-y-1">
            {flaggedReq.map((r) => (
              <li key={`r${r.id}`}>คำขอ #{r.id} {r.member} {r.is_demo && <DemoBadge />}: <span className="inline-flex flex-wrap gap-1 align-middle">{r.flags.map((f) => <FlagBadge key={f} flag={f} />)}</span></li>
            ))}
            {flaggedDrop.map((x) => (
              <li key={`d${x.id}`}>ใบส่งของ #{x.id} {x.partner_name} {x.is_demo && <DemoBadge />}: <span className="inline-flex flex-wrap gap-1 align-middle">{x.flags.map((f) => <FlagBadge key={f} flag={f} />)}</span></li>
            ))}
            {offVeh.map((v) => (
              <li key={`v${v.id}`}>{v.name} ปิดอยู่{v.inactive_reason ? `: ${v.inactive_reason}` : ""}</li>
            ))}
          </ul>
        </Card>
        <div className="text-sm"><Link className="text-emerald-700 underline" to="/admin/dispatch">ไปแดชบอร์ดจัดรถ</Link></div>
      </div>
    </Shell>
  );
}
