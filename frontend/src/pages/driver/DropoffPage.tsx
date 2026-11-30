import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Shell from "../../components/Shell";
import QrConfirm from "../../components/QrConfirm";
import { Badge, Button, Card, DemoBadge, ErrorBox, Loading } from "../../components/ui";
import { api } from "../../lib/api";
import { useLive, useLoad } from "../../lib/hooks";
import { baht, kg } from "../../lib/format";
import { FLAG_TH, type Dropoff } from "../../lib/types/B-drop";

export default function DriverDropoff() {
  const { id } = useParams();
  const { data, error, loading, reload } = useLoad<Dropoff>(id ? `/api/driver/dropoffs/${id}` : null);
  const meta = useLoad<any>("/api/meta");
  const name = (c: string) => meta.data?.materials?.find((m: any) => m.code === c)?.name_th ?? c;
  const pays: { id: string; label: string }[] = meta.data?.pay_methods ?? [];
  const [w, setW] = useState<Record<string, string>>({});
  const [pay, setPay] = useState("cash");
  const [ref, setRef] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useLive(["data_changed"], () => reload());
  useEffect(() => {
    if (data && data.status === "arrived") setW((o) => (Object.keys(o).length ? o : Object.fromEntries(data.items.map((i) => [i.material, String(i.load_kg)]))));
  }, [data?.status, data?.id]);

  const confirm = async (p: { code: string; lat: number; lng: number; simulated_position: string }) => {
    await api.post(`/api/driver/dropoffs/${id}/confirm`, { code: `YKD1:${id}:${p.code}`, lat: p.lat, lng: p.lng, simulated_position: p.simulated_position !== "gps" });
    reload();
  };
  const receive = async () => {
    if (!data) return;
    const items = data.items.map((i) => ({ material: i.material, weighed_kg: Number(w[i.material]) }));
    if (items.some((i) => !Number.isFinite(i.weighed_kg) || i.weighed_kg < 0)) { setErr("กรอกน้ำหนักที่ชั่งให้ครบทุกวัสดุ (ไม่มีให้ใส่ 0)"); return; }
    setErr(null); setBusy(true);
    try { await api.post(`/api/driver/dropoffs/${id}/receive`, { items, pay_method: pay, pay_ref: ref }); reload(); }
    catch (e: any) { setErr(e?.detail ?? "บันทึกไม่สำเร็จ ลองใหม่อีกครั้ง"); } finally { setBusy(false); }
  };

  const d = data;
  const est = d && d.status === "arrived"
    ? d.items.reduce((s, i) => s + (Number(w[i.material]) || 0) * (i.price_per_kg ?? 0), 0) : 0;
  return (
    <Shell role="driver" title="ส่งของที่ปลายทาง">
      <div data-testid="page-driver-dropoff" className="p-4 space-y-3">
        {loading && <Loading />}
        {error && <ErrorBox error={error} onRetry={reload} />}
        {d && (
          <>
            <Card className="p-4 space-y-1">
              <div className="flex justify-between gap-2"><div className="font-semibold">{d.partner_name}</div>{d.is_demo && <DemoBadge />}</div>
              <div className="text-sm text-slate-500">{d.address}</div>
              <div className="text-sm">ของบนรถ {kg(d.load_kg)} · ประมาณ {baht(d.est_amount)}</div>
              <div className="text-xs text-slate-400">ยอดประมาณคำนวณจากราคาล่าสุดของปลายทาง ยอดจริงคิดจากน้ำหนักที่ชั่ง</div>
            </Card>
            {d.status === "open" && (
              <Card className="p-4 space-y-3">
                <div className="font-medium">ขั้น 1: ยืนยันว่าถึงปลายทาง</div>
                <p className="text-sm text-slate-600">สแกน QR จากหน้าจอของคู่ค้า หรือพิมพ์รหัส 6 ตัว</p>
                <QrConfirm expectedPrefix="YKD1" target={{ lat: d.lat, lng: d.lng }} onSubmit={confirm} />
              </Card>
            )}
            {d.status === "arrived" && (
              <Card className="p-4 space-y-3">
                <div className="font-medium">ขั้น 2: ชั่งน้ำหนักและรับเงิน</div>
                {d.items.map((i) => (
                  <label key={i.material} className="flex items-center justify-between gap-3 text-sm">
                    <span>{name(i.material)} <span className="text-slate-400">(บนรถ {kg(i.load_kg)} · {i.price_per_kg != null ? `${baht(i.price_per_kg)}/กก.` : "ไม่มีราคา"})</span></span>
                    <input inputMode="decimal" aria-label={`น้ำหนัก ${name(i.material)}`} value={w[i.material] ?? ""}
                      onChange={(e) => setW({ ...w, [i.material]: e.target.value })}
                      className="w-24 rounded-lg border border-slate-300 px-2 py-2 text-right" />
                  </label>
                ))}
                <div className="text-sm font-medium">ยอดตามน้ำหนักที่กรอก (ประมาณ) {baht(est)}</div>
                <div className="grid grid-cols-3 gap-2" role="radiogroup" aria-label="วิธีรับเงิน">
                  {pays.map((p) => (
                    <button key={p.id} type="button" role="radio" aria-checked={pay === p.id} onClick={() => setPay(p.id)}
                      className={`rounded-xl border py-3 ${pay === p.id ? "border-emerald-600 bg-emerald-50 text-emerald-800 font-medium" : "border-slate-300 bg-white"}`}>{p.label}</button>
                  ))}
                </div>
                <input value={ref} onChange={(e) => setRef(e.target.value)} placeholder="เลขอ้างอิง (ถ้ามี)" aria-label="เลขอ้างอิง"
                  className="w-full rounded-xl border border-slate-300 px-3 py-3" />
                {err && <div role="alert" className="rounded-xl bg-red-50 text-red-700 border border-red-200 p-3 text-sm">{err}</div>}
                <Button type="button" className="w-full !py-4" disabled={busy} onClick={receive}>{busy ? "กำลังบันทึก..." : "บันทึกรับของและเงิน"}</Button>
              </Card>
            )}
            {d.status === "received" && (
              <Card className="p-4 space-y-2" >
                <div className="flex items-center gap-2 font-medium">บันทึกแล้ว {d.partner_ack_at ? <Badge tone="green">คู่ค้ายืนยันยอดแล้ว</Badge> : <Badge tone="amber">รอคู่ค้ายืนยันยอด</Badge>}</div>
                <ul className="text-sm divide-y">
                  {d.items.map((i) => (
                    <li key={i.material} className="flex justify-between py-1"><span>{name(i.material)}</span>
                      <span>{kg(i.weighed_kg)} × {baht(i.price_per_kg)} = {baht(i.amount)}</span></li>
                  ))}
                </ul>
                <div className="text-lg font-semibold" data-testid="drop-amount">ยอดเงิน {baht(d.amount)}</div>
                <div className="text-sm text-slate-600">รับด้วย {pays.find((p) => p.id === d.pay_method)?.label ?? d.pay_method}{d.pay_ref ? ` · อ้างอิง ${d.pay_ref}` : ""}</div>
                {d.flags.length > 0 && (
                  <div className="space-y-1">{d.flags.map((f, k) => <div key={k}><Badge tone="amber">ธง: {FLAG_TH(f)}</Badge></div>)}</div>
                )}
                <Link to="/driver/deliver"><Button type="button" variant="secondary" className="w-full">กลับไปรายการส่งของ</Button></Link>
              </Card>
            )}
            {d.status === "cancelled" && <Card className="p-4 text-slate-500">ใบส่งของนี้ถูกยกเลิก กลับไปรายการส่งของ</Card>}
          </>
        )}
      </div>
    </Shell>
  );
}
