import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import Shell from "../../components/Shell";
import MapView from "../../components/MapView";
import { Badge, Button, Card, DemoBadge, Empty, ErrorBox, Loading } from "../../components/ui";
import { api } from "../../lib/api";
import { useLive, useLoad } from "../../lib/hooks";
import { kg, windowLabel } from "../../lib/format";
import type { DriverRouteData } from "../../lib/types/A-ui";

const STATUS: Record<string, [string, "slate" | "amber" | "blue" | "green"]> = {
  pending: ["รอรับ", "slate"], confirmed: ["ยืนยันจุดแล้ว", "blue"], picked: ["รับของแล้ว", "green"], delivered: ["ส่งแล้ว", "green"],
};

export default function DriverRoute() {
  const [date, setDate] = useState<string>("");
  const { data, error, loading, reload } = useLoad<DriverRouteData>(`/api/driver/route${date ? `?date=${date}` : ""}`, [date]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useLive(["plan_updated", "request_updated", "notify"], (d, ev) => {
    if (ev === "notify" && d?.kind && d.kind !== "job_new") return;
    reload();
  });

  const ackAll = async () => {
    if (!data) return;
    setBusy(true); setErr(null);
    try { await api.post(`/api/driver/ack?date=${data.date}`); reload(); }
    catch (e: any) { setErr(e?.detail ?? "รับทราบไม่สำเร็จ ลองใหม่อีกครั้ง"); }
    finally { setBusy(false); }
  };

  const stops = data?.stops ?? [];
  const markers = useMemo(() => {
    const m: { id: string | number; lat: number; lng: number; color?: string; label?: string; popup?: string }[] = stops.filter((s) => s.lat != null).map((s) => ({
      id: s.id, lat: s.lat, lng: s.lng, color: data?.vehicle?.color ?? "#059669", label: String(s.seq ?? "•"),
      popup: `#${s.id} ${s.address ?? ""}`,
    }));
    for (const d of data?.plan?.dropoffs ?? []) m.push({ id: `d${d.partner_id}`, lat: d.lat, lng: d.lng, color: "#7c3aed", label: "โรงงาน", popup: d.name });
    return m;
  }, [data]);
  const lines = useMemo(() => {
    const pts = stops.filter((s) => s.lat != null && s.status !== "delivered").map((s) => [s.lat, s.lng] as [number, number]);
    return pts.length > 1 ? [{ points: pts, color: data?.vehicle?.color ?? "#059669" }] : [];
  }, [data]);
  const onTruck = stops.some((s) => s.status === "picked");

  return (
    <Shell role="driver" title="งานวันนี้">
      <div data-testid="page-driver-route" className="p-4 space-y-3">
        {error && <ErrorBox error={error} onRetry={reload} />}
        {err && <ErrorBox error={err} />}
        {loading && !data && <Loading />}
        {data && (
          <>
            {data.vehicle && <div className="text-sm text-slate-600">รถ {data.vehicle.name} · {data.vehicle.plate}</div>}
            <div className="flex gap-2 overflow-x-auto pb-1">
              {data.dates.map((d) => (
                <button key={d.date} onClick={() => setDate(d.date)}
                  className={`shrink-0 rounded-xl px-3 py-2 text-sm border ${data.date === d.date ? "bg-emerald-600 text-white border-emerald-600" : "bg-white border-slate-300"}`}>
                  <div className="font-medium">{d.label}</div>
                  <div className="text-xs opacity-80">{d.count} งาน{d.new_count > 0 && ` · ใหม่ ${d.new_count}`}</div>
                </button>
              ))}
            </div>
            {data.new_count > 0 && (
              <div data-testid="new-jobs-bar" className="rounded-2xl bg-amber-50 border border-amber-300 p-3 flex items-center justify-between gap-2">
                <span className="font-medium text-amber-900">มีงานใหม่ {data.new_count} จุด</span>
                <Button onClick={ackAll} disabled={busy}>{busy ? "กำลังบันทึก..." : "รับทราบทั้งหมด"}</Button>
              </div>
            )}
            {onTruck && (
              <Link to="/driver/deliver" className="block rounded-2xl bg-violet-600 text-white p-4 text-center font-medium">
                มีของบนรถ ไปส่งโรงงาน →
              </Link>
            )}
            {stops.length > 0 && <MapView markers={markers} lines={lines} height={260} />}
            {stops.length === 0 && <Empty text={`ไม่มีงานของ${data.date_label} เลือกวันอื่น หรือรอผู้ดูแลจัดงานให้`} />}
            <div className="space-y-2">
              {stops.map((s) => {
                const [label, tone] = STATUS[s.status] ?? [s.status, "slate" as const];
                return (
                  <Link key={s.id} to={`/driver/stop/${s.id}`} data-testid="stop-item" className="block">
                    <Card className={`flex gap-3 items-start ${s.is_new ? "!border-amber-400" : ""}`}>
                      <div className="h-9 w-9 shrink-0 rounded-full bg-emerald-600 text-white grid place-items-center font-semibold">{s.seq ?? "•"}</div>
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-medium">#{s.id} {s.member_name ?? ""}</span>
                          {s.is_new && <Badge tone="amber">ใหม่</Badge>}
                          <Badge tone={tone}>{label}</Badge>
                          {s.is_demo && <DemoBadge />}
                        </div>
                        <div className="text-sm text-slate-600 truncate">{s.address}</div>
                        <div className="text-xs text-slate-500">{windowLabel(s.window_id)} · {s.bag_count} ถุง · ประมาณ {kg(s.est_kg)}</div>
                      </div>
                    </Card>
                  </Link>
                );
              })}
            </div>
          </>
        )}
      </div>
    </Shell>
  );
}
