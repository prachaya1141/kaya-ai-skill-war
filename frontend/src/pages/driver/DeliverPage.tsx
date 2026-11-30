import { useState } from "react";
import { Link } from "react-router-dom";
import Shell from "../../components/Shell";
import { Badge, Button, Card, DemoBadge, Empty, ErrorBox, Loading } from "../../components/ui";
import { api } from "../../lib/api";
import { useLive, useLoad } from "../../lib/hooks";
import { baht, kg } from "../../lib/format";
import type { Dropoff } from "../../lib/types/B-drop";

const ST: Record<string, [string, "slate" | "green" | "amber" | "blue"]> = {
  open: ["รอไปส่ง", "slate"], arrived: ["ถึงแล้ว รอชั่ง", "blue"], received: ["รับของแล้ว", "green"],
};

export default function DriverDeliver() {
  const { data, error, loading, reload } = useLoad<{ date: string; dropoffs: Dropoff[] }>("/api/driver/dropoffs");
  const meta = useLoad<any>("/api/meta");
  const name = (c: string) => meta.data?.materials?.find((m: any) => m.code === c)?.name_th ?? c;
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useLive(["data_changed", "plan_updated", "request_updated"], () => reload());

  const center = async () => {
    if (!window.confirm("ส่งที่ศูนย์คัดแยกแทน? ใบส่งของที่ยังค้างจะถูกยกเลิกและจะไม่มีการบันทึกรับเงิน")) return;
    setBusy(true); setErr(null);
    try {
      const r = await api.post<{ delivered: number; cancelled_dropoffs: number }>("/api/driver/deliver", {});
      setMsg(`ส่งที่ศูนย์แล้ว ${r.delivered} คำขอ ยกเลิกใบส่งของ ${r.cancelled_dropoffs} ใบ`);
      reload();
    } catch (e: any) { setErr(e?.detail ?? "ส่งที่ศูนย์ไม่สำเร็จ ลองใหม่อีกครั้ง"); } finally { setBusy(false); }
  };

  const list = data?.dropoffs ?? [];
  return (
    <Shell role="driver" title="ส่งของ">
      <div data-testid="page-driver-deliver" className="p-4 space-y-3">
        {loading && <Loading />}
        {error && <ErrorBox error={error} onRetry={reload} />}
        {!loading && !error && list.length === 0 && <Empty text="ยังไม่มีของที่ต้องส่ง รับของจากสมาชิกก่อน แล้วใบส่งของจะขึ้นที่นี่" />}
        {list.map((d) => {
          const st = ST[d.status] ?? [d.status, "slate"];
          return (
            <Card key={d.id} className="p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div className="font-semibold">{d.partner_name}</div>
                <div className="flex gap-1">{d.is_demo && <DemoBadge />}<Badge tone={st[1]}>{st[0]}</Badge></div>
              </div>
              <div className="text-sm text-slate-500">{d.address}</div>
              <ul className="text-sm divide-y">
                {d.items.map((i) => (
                  <li key={i.material} className="flex justify-between py-1">
                    <span>{name(i.material)}</span>
                    <span>{kg(i.load_kg)} · {i.price_per_kg != null ? `${baht(i.price_per_kg)}/กก.` : "ไม่มีราคา"}</span>
                  </li>
                ))}
              </ul>
              <div className="flex justify-between text-sm font-medium">
                <span>รวม {kg(d.load_kg)}</span>
                <span>{d.status === "received" ? `ได้รับ ${baht(d.amount)}` : `ประมาณ ${baht(d.est_amount)}`}</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {d.status !== "received" && <Link to={`/driver/nav-drop/${d.id}`}><Button type="button" variant="secondary" className="w-full">นำทาง</Button></Link>}
                <Link to={`/driver/drop/${d.id}`} className={d.status === "received" ? "col-span-2" : ""}>
                  <Button type="button" className="w-full">{d.status === "received" ? "ดูใบรับของ" : d.status === "arrived" ? "ชั่งและรับเงิน" : "ถึงแล้ว ยืนยัน QR"}</Button>
                </Link>
              </div>
            </Card>
          );
        })}
        {msg && <div className="rounded-xl bg-emerald-50 text-emerald-800 p-3 text-sm">{msg}</div>}
        {err && <div role="alert" className="rounded-xl bg-red-50 text-red-700 p-3 text-sm">{err}</div>}
        <details className="rounded-2xl border border-slate-200 bg-white p-3">
          <summary className="cursor-pointer text-sm text-slate-600">ทางสำรอง: ส่งที่ศูนย์คัดแยก</summary>
          <p className="text-sm text-slate-500 my-2">ใช้เมื่อส่งโรงงานหรือร้านไม่ได้ ระบบจะปิดงานเป็นส่งแล้วและไม่มีการบันทึกเงิน</p>
          <Button type="button" variant="danger" disabled={busy} onClick={center}>{busy ? "กำลังบันทึก..." : "ยืนยันส่งที่ศูนย์"}</Button>
        </details>
      </div>
    </Shell>
  );
}
