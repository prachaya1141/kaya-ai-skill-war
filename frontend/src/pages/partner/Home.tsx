import { useState } from "react";
import Shell from "../../components/Shell";
import { Badge, Button, Card, DemoBadge, Empty, ErrorBox, Loading } from "../../components/ui";
import { api } from "../../lib/api";
import { useLive, useLoad } from "../../lib/hooks";
import { baht, kg } from "../../lib/format";
import { FLAG_TH, type PartnerMe } from "../../lib/types/B-drop";

export default function PartnerHome() {
  const { data, error, loading, reload } = useLoad<PartnerMe>("/api/partner/me");
  const meta = useLoad<any>("/api/meta");
  const name = (c: string) => meta.data?.materials?.find((m: any) => m.code === c)?.name_th ?? c;
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  useLive(["notify", "data_changed"], (d: any, ev?: string) => {
    if (ev === "notify" && !String(d?.kind ?? "").startsWith("dropoff")) return;
    reload();
  });
  const ack = async (id: number) => {
    setBusy(id); setErr(null);
    try { await api.post(`/api/partner/dropoffs/${id}/ack`, {}); reload(); }
    catch (e: any) { setErr(e?.detail ?? "ยืนยันยอดไม่สำเร็จ ลองใหม่อีกครั้ง"); } finally { setBusy(null); }
  };
  return (
    <Shell role="partner" title={data?.partner?.name ?? "คู่ค้า"}>
      <div data-testid="page-partner-home" className="p-4 space-y-4">
        {loading && <Loading />}
        {error && <ErrorBox error={error} onRetry={reload} />}
        {err && <div role="alert" className="rounded-xl bg-red-50 text-red-700 p-3 text-sm">{err}</div>}
        {data && (
          <>
            <h2 className="font-semibold">รถที่กำลังมาส่งวันนี้</h2>
            {data.incoming.length === 0 && <Empty text="ยังไม่มีรถที่กำลังมาส่ง เมื่อคนขับรับของและเลือกปลายทางนี้ จะขึ้นที่นี่เอง" />}
            {data.incoming.map((d) => (
              <Card key={d.id} className="p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <div className="font-medium">รถ {d.plate ?? d.vehicle_name}</div>
                  <div className="flex gap-1">{d.is_demo && <DemoBadge />}<Badge tone={d.status === "arrived" ? "blue" : "slate"}>{d.status === "arrived" ? "รถถึงแล้ว รอชั่ง" : "กำลังมา"}</Badge></div>
                </div>
                <div className="flex gap-4 items-center">
                  <img src={`/api/partner/dropoffs/${d.id}/qr.svg`} alt="QR ใบส่งของ" className="w-36 h-36 bg-white border rounded-xl" />
                  <div>
                    <div className="text-xs text-slate-500">รหัส 6 ตัว (ให้คนขับสแกนหรือพิมพ์)</div>
                    <div className="text-3xl font-bold tracking-widest" data-testid="partner-code">{d.code6}</div>
                  </div>
                </div>
                <ul className="text-sm divide-y">
                  {d.items.map((i) => <li key={i.material} className="flex justify-between py-1"><span>{name(i.material)}</span><span>{kg(i.load_kg)}</span></li>)}
                </ul>
                <div className="text-sm font-medium">รวม {kg(d.load_kg)} · ยอดประมาณ {baht(d.est_amount)}</div>
              </Card>
            ))}
            <h2 className="font-semibold">ใบรับของ</h2>
            {data.receipts.length === 0 && <Empty text="ยังไม่มีใบรับของ" />}
            {data.receipts.map((d) => (
              <Card key={d.id} className="p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <div className="font-medium">ใบ #{d.id} · รถ {d.plate ?? d.vehicle_name}</div>
                  <div className="flex gap-1">{d.is_demo && <DemoBadge />}{d.partner_ack_at ? <Badge tone="green">ยืนยันยอดแล้ว</Badge> : <Badge tone="amber">รอยืนยันยอด</Badge>}</div>
                </div>
                <ul className="text-sm divide-y">
                  {d.items.map((i) => <li key={i.material} className="flex justify-between py-1"><span>{name(i.material)}</span><span>{kg(i.weighed_kg)} × {baht(i.price_per_kg)} = {baht(i.amount)}</span></li>)}
                </ul>
                <div className="font-semibold">ยอดรวม {baht(d.amount)} · {d.pay_method}{d.pay_ref ? ` · ${d.pay_ref}` : ""}</div>
                {d.flags.map((f, k) => <div key={k}><Badge tone="amber">ธง: {FLAG_TH(f)}</Badge></div>)}
                {!d.partner_ack_at && <Button type="button" className="w-full" disabled={busy === d.id} onClick={() => ack(d.id)}>ยืนยันยอด {baht(d.amount)}</Button>}
              </Card>
            ))}
          </>
        )}
      </div>
    </Shell>
  );
}
