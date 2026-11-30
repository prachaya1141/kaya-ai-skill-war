import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Shell from "../../components/Shell";
import QrConfirm from "../../components/QrConfirm";
import { AiBadge, Badge, Button, Card, DemoBadge, ErrorBox, Loading } from "../../components/ui";
import { api } from "../../lib/api";
import { useLive, useLoad } from "../../lib/hooks";
import { kg, windowLabel } from "../../lib/format";
import type { DriverStopDetail } from "../../lib/types/A-ui";
import type { Meta } from "../../lib/types";

interface Check { found: boolean; mismatch: boolean; kg: string }

export default function DriverStop() {
  const { id } = useParams();
  const { data: s, error, loading, reload } = useLoad<DriverStopDetail>(id ? `/api/driver/stops/${id}` : null);
  const { data: meta } = useLoad<Meta>("/api/meta");
  const [checks, setChecks] = useState<Record<number, Check>>({});
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [done, setDone] = useState<{ actual_kg: number; points: number } | null>(null);

  useLive(["request_updated"], (d) => { if (!d || String(d.id) === id) reload(); });
  useEffect(() => {
    if (!s) return;
    setChecks((c) => {
      const n = { ...c };
      for (const b of s.bags) if (!n[b.id]) n[b.id] = { found: true, mismatch: !!b.mismatch, kg: b.actual_kg ? String(b.actual_kg) : "" };
      return n;
    });
  }, [s?.id, s?.bags.length]);

  const matName = (code: string) => meta?.materials.find((m) => m.code === code)?.name_th ?? code;
  const set = (bid: number, p: Partial<Check>) => setChecks((c) => ({ ...c, [bid]: { ...c[bid], ...p } }));

  const confirm = async (p: { code: string; lat: number; lng: number; simulated_position: string }) => {
    await api.post(`/api/driver/stops/${id}/confirm`, p);
    reload();
  };
  const pickup = async () => {
    if (!s) return;
    setErr(null);
    const bags = s.bags.map((b) => {
      const c = checks[b.id] ?? { found: true, mismatch: false, kg: "" };
      return { id: b.id, found: c.found, mismatch: c.found && c.mismatch, actual_kg: c.found ? Number(c.kg) || 0 : 0 };
    });
    const bad = s.bags.find((b, i) => bags[i].found && !(bags[i].actual_kg > 0));
    if (bad) { setErr(`ถุง ${bad.letter} พบแล้ว กรุณาใส่น้ำหนักจริงที่ชั่งได้ (มากกว่า 0)`); return; }
    setBusy(true);
    try {
      const r = await api.post<{ actual_kg: number; points: number }>(`/api/driver/stops/${id}/pickup`, { bags });
      setDone(r); reload();
    } catch (e: any) { setErr(e?.detail ?? "ยืนยันรับของไม่สำเร็จ ลองใหม่อีกครั้ง"); }
    finally { setBusy(false); }
  };

  const total = s ? s.bags.reduce((a, b) => a + (checks[b.id]?.found ? Number(checks[b.id]?.kg) || 0 : 0), 0) : 0;
  const step = s?.status === "pending" ? 1 : s?.status === "confirmed" ? 2 : 3;

  return (
    <Shell role="driver" title="จุดรับ">
      <div data-testid="page-driver-stop" className="p-4 space-y-3">
        {loading && !s && <Loading />}
        {error && <ErrorBox error={error} onRetry={reload} />}
        {s && (
          <>
            <Card className="space-y-1">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="font-semibold">#{s.id} {s.member_name}</span>
                {s.is_demo && <DemoBadge />}
                <Badge tone={step === 3 ? "green" : "blue"}>{step === 1 ? "ขั้น 1: ยืนยันจุด" : step === 2 ? "ขั้น 2: ตรวจรับ" : "รับของแล้ว"}</Badge>
              </div>
              <div className="text-sm text-slate-600">{s.address}</div>
              <div className="text-sm text-slate-500">{s.date_label} · {windowLabel(s.window_id)} · ประมาณ {kg(s.est_kg)}</div>
              {s.member_phone && <a className="text-sm text-emerald-700" href={`tel:${s.member_phone}`}>โทร {s.member_phone}</a>}
              {s.note && <div className="text-sm bg-slate-50 rounded-lg p-2">หมายเหตุ: {s.note}</div>}
              <Link to={`/driver/nav/${s.id}`}><Button type="button" variant="secondary" className="w-full !py-3 mt-1">นำทางไปจุดนี้</Button></Link>
            </Card>

            <Card className="space-y-2">
              <div className="font-medium">ถุงที่สมาชิกแจ้ง ({s.bags.length})</div>
              {s.bags.map((b) => {
                const c = checks[b.id];
                const items = (b.items ?? []).map((i) => `${matName(i.material)} ${i.count}`).join(", ");
                return (
                  <div key={b.id} data-testid="bag-row" className="rounded-xl border border-slate-200 p-3 space-y-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="h-7 w-7 rounded-full bg-slate-800 text-white grid place-items-center text-sm">{b.letter}</span>
                      <span className="font-medium">{b.name || b.label || `ถุง ${b.letter}`}</span>
                      <AiBadge source={b.ai_items ? "ai" : "manual"} />
                      {b.count_mode === "estimated" && <Badge tone="amber">จำนวนโดยประมาณ</Badge>}
                    </div>
                    <div className="text-sm text-slate-600">{items || "ไม่มีรายการ"} · ประมาณ {kg(b.est_kg)}</div>
                    {step === 2 && c && (
                      <div className="space-y-2">
                        <div className="grid grid-cols-2 gap-2">
                          <button type="button" aria-pressed={c.found} onClick={() => set(b.id, { found: true })}
                            className={`rounded-xl py-3 font-medium border ${c.found ? "bg-emerald-600 text-white border-emerald-600" : "bg-white border-slate-300"}`}>พบ</button>
                          <button type="button" aria-pressed={!c.found} onClick={() => set(b.id, { found: false })}
                            className={`rounded-xl py-3 font-medium border ${!c.found ? "bg-red-600 text-white border-red-600" : "bg-white border-slate-300"}`}>ไม่พบ</button>
                        </div>
                        {c.found && (
                          <>
                            <label className="flex items-center gap-2 text-sm">
                              <input type="checkbox" className="h-5 w-5" checked={c.mismatch} onChange={(e) => set(b.id, { mismatch: e.target.checked })} />
                              ของไม่ตรงกับที่แจ้ง
                            </label>
                            <input type="number" inputMode="decimal" min="0" step="0.1" value={c.kg} placeholder="น้ำหนักจริง (กก.)"
                              aria-label={`น้ำหนักจริงถุง ${b.letter}`} onChange={(e) => set(b.id, { kg: e.target.value })}
                              className="w-full rounded-xl border border-slate-300 px-4 py-3 text-lg" />
                          </>
                        )}
                      </div>
                    )}
                    {step === 3 && (
                      <div className="text-sm">{b.found ? <>พบ · {kg(b.actual_kg)}{b.mismatch ? " · ของไม่ตรง" : ""}</> : <span className="text-red-700">ไม่พบ</span>}</div>
                    )}
                  </div>
                );
              })}
            </Card>

            {step === 1 && (
              <Card className="space-y-2">
                <div className="font-medium">ขั้น 1: ยืนยันจุดด้วย QR ของสมาชิก</div>
                <QrConfirm expectedPrefix="YK1" target={{ lat: s.lat, lng: s.lng }} onSubmit={confirm} />
              </Card>
            )}
            {step === 2 && (
              <Card className="space-y-2">
                <div className="font-medium">ขั้น 2: ตรวจรับรายถุง · น้ำหนักรวม {kg(total)}</div>
                {err && <div role="alert" className="rounded-xl bg-red-50 text-red-700 border border-red-200 p-3 text-sm">{err}</div>}
                <Button type="button" className="w-full !py-4 text-lg" disabled={busy} onClick={pickup}>{busy ? "กำลังบันทึก..." : "ยืนยันรับของ"}</Button>
              </Card>
            )}
            {step === 3 && (
              <Card className="space-y-2 text-center">
                <div className="font-semibold text-emerald-700">รับของแล้ว {kg(done?.actual_kg ?? s.actual_kg)}</div>
                <Link to="/driver"><Button type="button" className="w-full !py-3">กลับไปรายการงาน</Button></Link>
              </Card>
            )}
          </>
        )}
      </div>
    </Shell>
  );
}
