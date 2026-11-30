import { Link } from "react-router-dom";
import Shell from "../../components/Shell";
import { Badge, Button, Card, DemoBadge, Empty, ErrorBox, Loading } from "../../components/ui";
import { baht, dateTh, kg, windowLabel } from "../../lib/format";
import { useAuth } from "../../lib/auth";
import { useLive, useLoad } from "../../lib/hooks";
import type { RequestSummary } from "../../lib/types/A-flow";
import { EasyToggle, STATUS_ICON, useEasy } from "./easy";

export const STATUS: Record<string, [string, "amber" | "blue" | "violet" | "green"]> = {
  pending: ["รอรถมารับ", "amber"], confirmed: ["คนขับถึงจุดแล้ว", "blue"], picked: ["รับของแล้ว", "violet"], delivered: ["ส่งถึงปลายทางแล้ว", "green"],
};

function Row({ r }: { r: RequestSummary }) {
  const [easy] = useEasy();
  const [t0, tone] = STATUS[r.status] ?? [r.status, "amber" as const];
  const t = easy ? `${STATUS_ICON[r.status] ?? ""} ${t0}` : t0;
  return (
    <Link to={`/member/requests/${r.id}`} data-testid="request-row">
      <Card className="flex items-center gap-3 hover:border-emerald-400">
        <div className="flex-1 min-w-0">
          <div className="font-medium">คำขอ #{r.id} · {dateTh(r.date)} {windowLabel(r.window_id)} น.</div>
          <div className="text-sm text-slate-500">{r.bag_count ?? ""} ถุง · {kg(r.actual_kg ?? r.est_kg)}{r.actual_kg ? " (ชั่งจริง)" : " (ประมาณ)"} · {easy ? "ประมาณ " : ""}{baht(r.est_value)}</div>
          {r.actual_kg != null && r.points != null && <div className="text-sm text-emerald-700" data-testid="row-points">ได้ {Math.round(r.points).toLocaleString("th-TH")} แต้ม</div>}
        </div>
        <div className="flex flex-col items-end gap-1">
          <Badge tone={tone}>{t}</Badge>
          {r.is_demo && <DemoBadge />}
        </div>
      </Card>
    </Link>
  );
}

export default function MemberHome() {
  const { user } = useAuth();
  const list = useLoad<RequestSummary[]>("/api/my/requests");
  useLive(["request_updated", "plan_updated", "request_created"], () => list.reload());
  const [easy] = useEasy();
  const all = list.data ?? [];
  const today = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);
  const upcoming = all.filter((r) => r.status !== "delivered" && r.date >= today).sort((a, b) => (a.date + a.window_id).localeCompare(b.date + b.window_id));
  const history = all.filter((r) => !upcoming.includes(r));
  return (
    <Shell role="member" title="หน้าแรก">
      <div data-testid="page-member-home" className={`p-3 max-w-2xl mx-auto space-y-4${easy ? " easy" : ""}`}>
        <EasyToggle />
        <Card className="flex items-center justify-between">
          <div>
            <div className="text-sm text-slate-500">สวัสดี</div>
            <div className="font-semibold">{user?.display_name}</div>
            <div className="text-sm text-emerald-700">แต้มสะสม {Math.round(user?.points ?? 0).toLocaleString("th-TH")} แต้ม</div>
          </div>
          <Link to="/member/new"><Button>{easy ? "แจ้งให้มารับขยะ" : "แจ้งรับขยะ"}</Button></Link>
        </Card>
        {list.loading && !list.data && <Loading />}
        {list.error && <ErrorBox error={list.error} onRetry={list.reload} />}
        <section className="space-y-2">
          <h2 className="font-semibold">{easy ? "นัดที่จะมาถึง" : "นัดรับที่กำลังจะมาถึง"}</h2>
          {list.data && upcoming.length === 0 && <Empty text={easy ? "ยังไม่มีนัด กดปุ่ม “แจ้งให้มารับขยะ”" : "ยังไม่มีนัดรับ กด “แจ้งรับขยะ” เพื่อเริ่ม"} />}
          {upcoming.map((r) => <Row key={r.id} r={r} />)}
        </section>
        <section className="space-y-2">
          <h2 className="font-semibold">ประวัติ</h2>
          {list.data && history.length === 0 && <Empty text="ยังไม่มีประวัติ" />}
          {history.map((r) => <Row key={r.id} r={r} />)}
        </section>
      </div>
    </Shell>
  );
}
