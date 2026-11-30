import { useParams } from "react-router-dom";
import Shell from "../../components/Shell";
import AiTrace from "../../components/AiTrace";
import { AiBadge, Badge, Card, DemoBadge, ErrorBox, Loading } from "../../components/ui";
import { getToken } from "../../lib/api";
import { baht, dateTh, kg, windowLabel } from "../../lib/format";
import { useLive, useLoad } from "../../lib/hooks";
import type { RequestDetailT } from "../../lib/types/A-flow";
import { STATUS } from "./Home";
import { EasyToggle, STATUS_ICON, useEasy } from "./easy";

const FLAGS: Record<string, string> = {
  below_min: "น้ำหนักต่ำกว่าขั้นต่ำ", mixed: "มีถุงของปน", bag_rejected: "มีถุงที่ไม่รับ", mock_ai: "ผลจำลอง ไม่ได้อ่านจากรูป",
  scan_far: "ยืนยันจุดไกลจากหมุด", scan_no_gps: "ไม่มีตำแหน่ง GPS", partial: "รับบางส่วน", mismatch: "ของไม่ตรงที่แจ้ง", weight_diff: "น้ำหนักต่างจากที่ประเมิน",
};
const hm = (s?: string | null) => (s ? s.slice(11, 16) + " น." : "");

export default function MemberRequestDetail() {
  const { id } = useParams();
  const r = useLoad<RequestDetailT>(id ? `/api/requests/${id}` : null);
  useLive(["request_updated", "plan_updated"], () => r.reload());
  const [easy] = useEasy();
  const d = r.data;
  const idx = d ? ["pending", "confirmed", "picked", "delivered"].indexOf(d.status) : 0;
  const times = d ? [d.created_at, d.confirmed_at, d.picked_at, d.delivered_at] : [];
  const labels = easy ? ["แจ้งแล้ว รอรถมา", "คนขับมาถึงแล้ว", "รับของแล้ว", "ส่งของถึงปลายทางแล้ว"] : ["แจ้งรับแล้ว รอรถ", "คนขับถึงจุดและยืนยัน", "รับของแล้ว", "ส่งถึงปลายทางแล้ว"];
  const aiSource = d?.flags.includes("mock_ai") ? "mock" : "ai";
  return (
    <Shell role="member" title={`คำขอ #${id}`}>
      <div data-testid="page-member-request" className={`p-3 max-w-2xl mx-auto space-y-4${easy ? " easy" : ""}`}>
        <EasyToggle />
        {r.loading && !d && <Loading />}
        {r.error && <ErrorBox error={r.error} onRetry={r.reload} />}
        {d && (
          <>
            {d.note?.startsWith("แจ้งรับแทนโดย") && (
              <div data-testid="assisted-note" className="rounded-xl border-2 border-sky-300 bg-sky-50 p-3 text-sky-900 font-semibold">
                🧑‍💼 {d.note}
              </div>
            )}
            <Card className="space-y-2">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-semibold">นัดรับ {dateTh(d.date)} {windowLabel(d.window_id)} น.</span>
                <Badge tone={STATUS[d.status]?.[1] ?? "slate"}>{easy ? `${STATUS_ICON[d.status] ?? ""} ` : ""}{STATUS[d.status]?.[0] ?? d.status}</Badge>
                {d.is_demo && <DemoBadge />}
              </div>
              {d.address && <div className="text-sm text-slate-600">{d.address}</div>}
              {d.vehicle && <div className="text-sm text-slate-600">รถ {d.vehicle.name} ({d.vehicle.plate}){d.eta_min != null ? ` · ถึงประมาณ ${Math.floor(d.eta_min / 60)}:${String(d.eta_min % 60).padStart(2, "0")} น.` : ""}</div>}
              <div className="text-sm">น้ำหนัก {d.actual_kg ? `${kg(d.actual_kg)} (ชั่งจริง)` : `${kg(d.est_kg)} (ประมาณ)`} · มูลค่าประมาณ {baht(d.est_value)}{d.points ? ` · ได้ ${Math.round(d.points)} แต้ม` : ""}</div>
              {d.flags.length > 0 && <div className="flex flex-wrap gap-1">{d.flags.map((f) => <Badge key={f} tone="amber">{easy ? "⚠ " : ""}{FLAGS[f] ?? f}</Badge>)}</div>}
            </Card>

            <Card>
              <ol className="space-y-3" data-testid="timeline">
                {labels.map((l, i) => (
                  <li key={l} className="flex gap-3 items-center">
                    <span className={`size-6 rounded-full grid place-items-center text-xs text-white shrink-0 ${i <= idx ? "bg-emerald-600" : "bg-slate-300"}`}>{i <= idx ? "✓" : i + 1}</span>
                    <span className={i <= idx ? "font-medium" : "text-slate-400"}>{l}</span>
                    <span className="ml-auto text-xs text-slate-500">{i <= idx ? hm(times[i]) : ""}</span>
                  </li>
                ))}
              </ol>
            </Card>

            {d.qr_text && d.status !== "delivered" && (
              <Card className="text-center space-y-2">
                <div className="font-semibold">{easy ? "ให้คนขับสแกนตรงนี้" : "แสดงให้คนขับสแกนเมื่อรถมาถึง"}</div>
                <img src={`/api/requests/${d.id}/qr.svg?token=${encodeURIComponent(getToken() ?? "")}`} alt="QR ยืนยันจุดรับ" className="mx-auto size-48" />
                <div className="text-sm text-slate-500">หรือบอกรหัส 6 ตัว</div>
                <div data-testid="code6" className="text-3xl font-mono font-bold tracking-widest">{d.code6}</div>
              </Card>
            )}

            <div className="space-y-2">
              <h2 className="font-semibold">{easy ? "ถุงของคุณ" : "ถุงของคุณ (เขียนป้ายบนถุง)"}</h2>
              {d.bags.map((b) => (
                <Card key={b.id} className="space-y-1" >
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-bold text-lg">{b.label}</span>
                    <span className="text-sm text-slate-600">{b.name}</span>
                    <span className="ml-auto text-sm">{kg(b.actual_kg ?? b.est_kg)}</span>
                  </div>
                  {b.items.map((it) => {
                    const ai = b.ai_items?.find((a) => a.material === it.material)?.count;
                    return (
                      <div key={it.material} className="flex items-center gap-2 text-sm">
                        <span className="flex-1">{it.material}</span>
                        {ai !== undefined && <span className="text-xs bg-violet-100 text-violet-700 rounded-full px-2 py-0.5">{easy ? "AI นับได้ " : "AI นับ "}{ai}</span>}
                        <span className={ai !== undefined && ai !== it.count ? "font-semibold text-emerald-700" : ""}>{ai !== undefined && ai !== it.count ? "แก้เป็น " : ""}{it.count} ชิ้น</span>
                      </div>
                    );
                  })}
                  {b.ai_items && <AiBadge source={aiSource} />}
                  {b.accepted === 0 && <Badge tone="red">{easy ? "✖ " : ""}ไม่รับถุงนี้</Badge>}
                </Card>
              ))}
            </div>

            {d.trace_id && <AiTrace traceId={d.trace_id} />}
          </>
        )}
      </div>
    </Shell>
  );
}
