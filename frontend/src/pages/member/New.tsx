import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import Shell from "../../components/Shell";
import MapView from "../../components/MapView";
import AiTrace from "../../components/AiTrace";
import { CameraIcon } from "../../components/icons";
import { AiBadge, Badge, Button, Card, DateTabs, ErrorBox, Loading, type AiSource } from "../../components/ui";
import { api, ApiError } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { baht, kg, windowLabel } from "../../lib/format";
import { useLoad } from "../../lib/hooks";
import type { Meta } from "../../lib/types";
import type { DraftBag, FlowItem, GuidanceItem, IntakeResult } from "../../lib/types/A-flow";
import { EasyToggle, useEasy } from "./easy";

const SIZES: Record<string, string> = { S: "เล็ก (1 หน่วย)", M: "กลาง (2 หน่วย)", L: "ใหญ่ (4 หน่วย)" };
let seq = 0;
const newKey = () => `b${++seq}`;
const emptyBag = (n: number): DraftBag => ({
  key: newKey(), name: `ถุง ${String.fromCharCode(65 + n)}`, box: null, container_type: "bag", size: "M", mixed: false,
  count_mode: "exact", visibility: "full", ai_items: null, items: [], from_ai: false,
});
const sourceOf = (mode?: string): AiSource => (mode === "ai" || mode === "ai_local" || mode === "mock" ? mode : "manual");

interface Job { status: string; step?: string; result?: IntakeResult; error?: string }

export default function MemberNew() {
  const nav = useNavigate();
  const { user } = useAuth();
  const meta = useLoad<Meta>("/api/meta");
  const [files, setFiles] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);
  const [step, setStep] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [results, setResults] = useState<IntakeResult[]>([]);
  const [bags, setBags] = useState<DraftBag[]>([]);
  const [stage, setStage] = useState<1 | 2 | 3>(1);
  const [err, setErr] = useState<string | null>(null);
  const [date, setDate] = useState("");
  const [win, setWin] = useState<number | string | null>(null);
  const [pin, setPin] = useState<[number, number] | null>(null);
  const [address, setAddress] = useState("");
  const [allowTraining, setAllowTraining] = useState(true);
  const [sending, setSending] = useState(false);
  const addFiles = (list: FileList | null) => setFiles((prev) => [...prev, ...Array.from(list ?? []).filter((f) => f.type.startsWith("image/"))].slice(0, 8));
  const [drag, setDrag] = useState(false);
  const urls = useMemo(() => files.map((f) => URL.createObjectURL(f)), [files]);
  const alive = useRef(true);
  useEffect(() => () => { alive.current = false; }, []);

  const m = meta.data;
  useEffect(() => { if (m && !date) setDate(m.dates[0].date); }, [m, date]);
  useEffect(() => {
    if (user && !pin) {
      if (user.lat && user.lng) setPin([user.lat, user.lng]);
      if (user.address && !address) setAddress(user.address);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const mats = useMemo(() => new Map((m?.materials ?? []).map((x) => [x.code, x])), [m]);
  const dateInfo = m?.dates.find((d) => d.date === date);
  const past = (id: number | string) => !!dateInfo?.past_windows.map(String).includes(String(id));
  useEffect(() => { if (win != null && past(win)) setWin(null); /* eslint-disable-next-line */ }, [date]);

  const mode = results[0]?.mode;
  const mainTrace = results[0];
  const guidance: GuidanceItem[] = useMemo(() => {
    const seen = new Map<string, GuidanceItem>();
    for (const r of results) for (const g of r.guidance?.items ?? []) if (!seen.has(g.material)) seen.set(g.material, g);
    return [...seen.values()];
  }, [results]);
  const notes = results.flatMap((r) => r.notes ?? []);

  const totals = useMemo(() => {
    let k = 0, v = 0, u = 0;
    for (const b of bags) {
      u += { S: 1, M: 2, L: 4 }[b.size];
      for (const it of b.items) {
        const x = mats.get(it.material);
        if (!x) continue;
        k += it.count * x.kg_per_piece;
        if (x.accepted) v += it.count * x.kg_per_piece * x.price_per_kg;
      }
    }
    return { kg: k, value: v, units: u };
  }, [bags, mats]);

  async function pollJob(id: string): Promise<IntakeResult> {
    for (let i = 0; i < 400; i++) {
      const s = await api.get<Job>(`/api/analyze/${id}`);
      if (alive.current) setStep(s.step ?? null);
      if (s.status === "done" && s.result) return s.result;
      if (s.status === "error") throw new Error(s.error || "AI วิเคราะห์ไม่สำเร็จ");
      await new Promise((r) => setTimeout(r, 700));
    }
    throw new Error("AI ใช้เวลานานเกินไป ลองใหม่หรือกรอกจำนวนเอง");
  }

  async function analyze() {
    setErr(null); setBusy(true); setResults([]); setStep("classify");
    try {
      const out: IntakeResult[] = [];
      const draft: DraftBag[] = [];
      for (const f of files) {
        const fd = new FormData();
        fd.append("files", f);
        const j: any = await api.upload("/api/analyze", fd);
        const id: string = j.job ?? j.id ?? j.jobs?.[0];
        setJobId(id);
        const photoId = j.photo_id ?? j.photo_ids?.[0] ?? j.photos?.[0]?.id ?? j.photos?.[0];
        const r = await pollJob(id);
        r.photo_id = r.photo_id ?? (typeof photoId === "number" ? photoId : undefined);
        out.push(r);
        for (const b of r.bags ?? []) {
          draft.push({
            key: newKey(), name: b.label || `ถุง ${b.letter}`, photo_id: r.photo_id, box: b.box, container_type: b.container_type,
            size: b.size, mixed: b.mixed, count_mode: b.count_mode, visibility: b.visibility,
            ai_items: r.mode === "manual" ? null : b.items.map((i) => ({ ...i })), items: b.items.map((i) => ({ ...i })),
            from_ai: r.mode !== "manual", prep_advice: b.prep_advice,
          });
        }
        setResults([...out]);
      }
      setBags(draft.length ? draft : [emptyBag(0)]);
      setStage(2);
    } catch (e: any) {
      setErr((e as ApiError).detail ?? e.message ?? "วิเคราะห์ไม่สำเร็จ");
    } finally {
      if (alive.current) { setBusy(false); setStep(null); }
    }
  }

  function manual() { setResults([]); setBags([emptyBag(0)]); setStage(2); }
  const patch = (key: string, f: (b: DraftBag) => DraftBag) => setBags((bs) => bs.map((b) => (b.key === key ? f(b) : b)));
  const setCount = (key: string, mat: string, count: number) =>
    patch(key, (b) => ({ ...b, items: b.items.map((i) => (i.material === mat ? { ...i, count: Math.max(0, Math.min(1000, count || 0)) } : i)) }));

  const validBags = bags.filter((b) => b.items.some((i) => i.count > 0));
  const canSend = validBags.length > 0 && !!date && win != null && !!pin && !sending;

  async function submit() {
    setErr(null); setSending(true);
    try {
      const body = {
        pickup_date: date, window_id: win, lat: pin![0], lng: pin![1], address,
        allow_training: allowTraining, ai_mode: mode, trace_id: mainTrace?.trace_id,
        photo_ids: [...new Set(results.map((r) => r.photo_id).filter(Boolean))],
        bags: validBags.map((b) => ({
          name: b.name, photo_id: b.photo_id, box: b.box, container_type: b.container_type, size: b.size, mixed: b.mixed,
          count_mode: b.count_mode, visibility: b.visibility, ai_items: b.ai_items, items: b.items.filter((i) => i.count > 0),
        })),
      };
      const r = await api.post<{ id: number }>("/api/requests", body);
      nav(`/member/requests/${r.id}`);
    } catch (e: any) {
      setErr(e.detail ?? "แจ้งรับไม่สำเร็จ ลองใหม่อีกครั้ง");
      setSending(false);
    }
  }

  const [easy] = useEasy();
  const full = busy || files.length >= 8;
  return (
    <Shell role="member" title="แจ้งรับขยะ">
      <div data-testid="page-member-new" className={`space-y-4 p-3 max-w-2xl mx-auto${easy ? " easy" : ""}`}>
        <EasyToggle />
        <ol className="flex gap-2 text-sm">
          {["1 ถ่ายรูป", "2 ตรวจถุง", "3 นัดรับ"].map((t, i) => (
            <li key={t} className={`flex-1 text-center rounded-full py-1.5 ${stage === i + 1 ? "bg-emerald-600 text-white" : stage > i + 1 ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-500"}`}>{easy && stage > i + 1 ? "✓ " : ""}{t}</li>
          ))}
        </ol>
        {meta.loading && <Loading />}
        {meta.error && <ErrorBox error={meta.error} onRetry={meta.reload} />}
        {err && <ErrorBox error={err} />}

        {stage === 1 && (
          <Card className="space-y-3">
            <div className="font-semibold">ถ่ายรูปถุงรีไซเคิล</div>
            <p className="text-sm text-slate-600">{easy ? "ถ่ายรูปถุงขยะ AI จะช่วยนับให้ คุณตรวจและแก้เลขได้" : "แนบรูปถุงหรือกองของที่จะให้รับ AI จะแยกถุงและนับชิ้นให้ แล้วคุณตรวจและแก้ได้"}</p>
            <label data-testid="photo-drop"
              onDragOver={(e) => { e.preventDefault(); if (!full) setDrag(true); }}
              onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); if (!full) addFiles(e.dataTransfer.files); }}
              className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed px-4 py-8 text-center transition-colors duration-150 ease-out focus-within:ring-2 focus-within:ring-emerald-600 focus-within:ring-offset-2 ${drag ? "border-emerald-600 bg-emerald-100" : "border-emerald-400 bg-emerald-50 hover:border-emerald-600 hover:bg-emerald-100/70"} ${full ? "pointer-events-none opacity-50" : ""}`}>
              <span aria-hidden className="grid size-14 place-items-center rounded-2xl bg-emerald-600 text-white shadow-sm [&>svg]:h-7 [&>svg]:w-7"><CameraIcon /></span>
              <span className="font-semibold text-slate-900">{easy ? "แตะเพื่อถ่ายรูปถุงขยะ" : "แตะเพื่อถ่ายรูปหรือเลือกรูป"}</span>
              <span className="text-sm text-slate-600">แนบได้หลายรูปพร้อมกัน (สูงสุด 8 รูป · {files.length}/8) ไม่บังคับเปิดกล้อง หรือลากไฟล์มาวาง</span>
              <input data-testid="photo-input" type="file" accept="image/*" multiple disabled={full} className="sr-only"
                onChange={(e) => { addFiles(e.target.files); e.target.value = ""; }} />
            </label>
            {files.length > 0 && (
              <div className="flex gap-2 overflow-x-auto">
                {urls.map((u, i) => <img key={u} src={u} alt={`รูป ${i + 1}`} className="h-24 rounded-xl border object-cover" />)}
              </div>
            )}
            {(busy || results.length > 0) && (
              <AiTrace running={busy} activeStep={step} jobId={jobId} steps={mainTrace?.steps} traceId={mainTrace?.steps ? undefined : mainTrace?.trace_id} />
            )}
            <div className="flex flex-wrap gap-2">
              <Button data-testid="analyze-btn" disabled={!files.length || busy} onClick={analyze}>{busy ? "AI กำลังทำงาน..." : easy ? "ให้ AI ช่วยนับ (ถ่ายรูปแล้ว)" : "ให้ AI ช่วยนับ"}</Button>
              <Button variant="secondary" disabled={busy} onClick={manual}>{easy ? "ไม่มีรูป ฉันกรอกเอง" : "ไม่มีรูป กรอกจำนวนเอง"}</Button>
            </div>
          </Card>
        )}

        {stage >= 2 && (
          <>
            {results.length > 0 && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 flex-wrap">
                  <AiBadge source={sourceOf(mode)} />
                  {mode === "mock" && <span className="text-sm text-amber-700">{easy ? "⚠ " : ""}ผลจำลองสำหรับทดสอบ ไม่ได้อ่านจากรูปจริง ตรวจจำนวนให้ละเอียด</span>}
                  {mode === "manual" && <span className="text-sm text-slate-600">AI ไม่ได้อ่านรูป กรอกจำนวนเองด้านล่าง</span>}
                </div>
                {notes.map((n, i) => <div key={i} className="rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-sm p-2">{n}</div>)}
                <AiTrace steps={mainTrace?.steps} traceId={mainTrace?.steps ? undefined : mainTrace?.trace_id} />
              </div>
            )}

            <div className="space-y-3">
              {bags.map((b, idx) => (
                <Card key={b.key} className="space-y-3" >
                  <div data-testid="bag-card" className="flex flex-wrap items-center gap-2">
                    {b.photo_id && <img src={`/api/photos/${b.photo_id}.jpg?token=${encodeURIComponent(sessionStorage.getItem("khaya_token") ?? "")}`} alt="" className="size-12 shrink-0 rounded-lg object-cover" />}
                    <input value={b.name} onChange={(e) => patch(b.key, (x) => ({ ...x, name: e.target.value }))} maxLength={40}
                      className="min-h-11 min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 font-medium" aria-label="ชื่อถุง" />
                    <button type="button" className="min-h-11 shrink-0 rounded-lg px-3 text-sm font-medium text-red-700 hover:bg-red-50" onClick={() => setBags((bs) => bs.filter((x) => x.key !== b.key))} aria-label={`ลบ${b.name}`}>ลบ</button>
                    <select value={b.size} onChange={(e) => patch(b.key, (x) => ({ ...x, size: e.target.value as DraftBag["size"] }))}
                      className="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm" aria-label="ขนาดถุง">
                      {Object.entries(SIZES).map(([k, v]) => <option key={k} value={k}>ขนาด{v}</option>)}
                    </select>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                  {b.from_ai ? <AiBadge source={sourceOf(mode)} /> : <AiBadge source="manual" />}
                  {b.count_mode === "estimated" && <Badge tone="amber">นับโดยประมาณ</Badge>}
                  </div>
                  <div className="space-y-2">
                    {b.items.map((it) => {
                      const ai = b.ai_items?.find((a) => a.material === it.material)?.count;
                      return (
                        <div key={it.material} className="flex items-center gap-2">
                          <span className="min-w-0 flex-1 text-sm">{mats.get(it.material)?.name_th ?? it.material}</span>
                          {b.ai_items && <span className="shrink-0 whitespace-nowrap rounded-full bg-violet-100 px-2 py-0.5 text-xs text-violet-800">AI นับ {ai ?? 0}</span>}
                          <Button variant="secondary" className="!px-3" onClick={() => setCount(b.key, it.material, it.count - 1)} aria-label="ลด">−</Button>
                          <input type="number" min={0} value={it.count} onChange={(e) => setCount(b.key, it.material, Number(e.target.value))}
                            className="w-16 rounded-lg border border-slate-300 px-2 py-2 text-center" aria-label={`จำนวน ${it.material}`} />
                          <Button variant="secondary" className="!px-3" onClick={() => setCount(b.key, it.material, it.count + 1)} aria-label="เพิ่ม">+</Button>
                        </div>
                      );
                    })}
                    {b.items.length === 0 && <div className="text-sm text-slate-500">ยังไม่มีวัสดุ เลือกวัสดุด้านล่างแล้วใส่จำนวน</div>}
                    <select value="" aria-label="เพิ่มวัสดุ"
                      onChange={(e) => e.target.value && patch(b.key, (x) => ({ ...x, mixed: x.items.length > 0 || x.mixed, items: [...x.items, { material: e.target.value, count: 1 }] }))}
                      className="w-full rounded-lg border border-dashed border-slate-300 px-2 py-2 text-sm text-slate-600">
                      <option value="">+ เพิ่มวัสดุในถุงนี้</option>
                      {(m?.materials ?? []).filter((x) => !b.items.some((i) => i.material === x.code)).map((x) => <option key={x.code} value={x.code}>{x.name_th}</option>)}
                    </select>
                  </div>
                  {b.prep_advice && <p className="text-sm text-slate-600">{b.prep_advice}</p>}
                  <div className="text-xs text-slate-400">ถุงที่ {idx + 1}</div>
                </Card>
              ))}
              <Button variant="secondary" className="w-full" data-testid="add-bag" onClick={() => setBags((bs) => [...bs, emptyBag(bs.length)])}>เพิ่มถุงอีกใบ (กรอกจำนวนเอง)</Button>
            </div>

            {guidance.length > 0 && (
              <div className="space-y-2">
                <div className="flex items-center gap-2 font-semibold">คำแนะนำสำหรับของที่พบ <AiBadge source={sourceOf(mode)} /></div>
                {guidance.map((g) => (
                  <Card key={g.material} className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium">{mats.get(g.material)?.name_th ?? g.material}</span>
                      {g.accepted === false && <Badge tone="red">ไม่รับ</Badge>}
                      {g.factory && <Badge tone="blue">ส่งที่ {g.factory}</Badge>}
                    </div>
                    <p className="text-sm text-slate-700">{g.advice}</p>
                  </Card>
                ))}
              </div>
            )}

            <Card className="grid grid-cols-3 text-center">
              <div><div className="text-xs text-slate-500">ขนาดรวม</div><div className="font-semibold">{totals.units} หน่วย</div></div>
              <div><div className="text-xs text-slate-500">น้ำหนักประมาณ</div><div className="font-semibold">{kg(totals.kg)}</div></div>
              <div><div className="text-xs text-slate-500">มูลค่าประมาณ</div><div className="font-semibold">{baht(totals.value)}</div></div>
              <div className="col-span-3 text-xs text-slate-400 mt-1">คำนวณจากจำนวนชิ้นที่คุณยืนยัน (ค่าตัวอย่างกก./ชิ้นและราคา) ยอดจริงขึ้นกับน้ำหนักที่คนขับชั่ง</div>
            </Card>
            {stage === 2 && <Button className="w-full" disabled={!validBags.length} onClick={() => setStage(3)}>{easy ? "ถัดไป เลือกวันมารับ" : "ถัดไป เลือกวันและจุดรับ"}</Button>}
          </>
        )}

        {stage === 3 && m && (
          <Card className="space-y-4">
            <div className="font-semibold">เลือกวันและช่วงเวลา</div>
            <DateTabs dates={m.dates} value={date} onChange={setDate} />
            <div className="grid grid-cols-2 gap-2">
              {m.windows.map((w) => {
                const dis = past(w.id);
                return (
                  <button key={w.id} disabled={dis} data-testid={`window-${w.id}`} onClick={() => setWin(w.id)}
                    className={`rounded-xl border px-3 py-2 text-sm ${win === w.id ? "bg-emerald-600 text-white border-emerald-600" : "bg-white border-slate-300"} disabled:opacity-40 disabled:line-through`}>
                    <span className="num">{windowLabel(w.id)} น.</span>{dis && <div className="text-xs">ผ่านไปแล้ว</div>}
                  </button>
                );
              })}
            </div>
            <div>
              <div className="font-semibold mb-1">ปักหมุดจุดรับ</div>
              <p className="text-xs text-slate-500 mb-2">แตะแผนที่เพื่อย้ายหมุด</p>
              <MapView center={pin ?? [m.depot.lat, m.depot.lng]} markers={pin ? [{ id: "pin", lat: pin[0], lng: pin[1], label: "รับ" }] : []}
                onPick={(a, b) => setPin([a, b])} height={240} />
              {!pin && <div className="text-sm text-amber-700 mt-1">{easy ? "⚠ " : ""}ยังไม่ได้ปักหมุด {easy ? "แตะบนแผนที่ตรงบ้านคุณ" : ""}</div>}
              <input value={address} onChange={(e) => setAddress(e.target.value)} placeholder="ที่อยู่หรือจุดสังเกต (ไม่บังคับ)"
                className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <label className="flex gap-2 text-sm items-start">
              <input type="checkbox" checked={allowTraining} onChange={(e) => setAllowTraining(e.target.checked)} className="mt-1" />
              <span>อนุญาตให้ใช้รูปนี้ช่วยสอน AI (สอนผ่าน prompt ไม่ได้ปรับน้ำหนักโมเดล)</span>
            </label>
            <div className="flex gap-2">
              <Button variant="secondary" onClick={() => setStage(2)}>ย้อนกลับ</Button>
              <Button data-testid="submit-request" className="flex-1" disabled={!canSend} onClick={submit}>{sending ? "กำลังแจ้งรับ..." : easy ? "ยืนยัน แจ้งให้มารับ" : "แจ้งรับ"}</Button>
            </div>
            {!canSend && !sending && <p className="text-xs text-slate-500">เลือกช่วงเวลาและปักหมุดให้ครบก่อนแจ้งรับ</p>}
          </Card>
        )}
      </div>
    </Shell>
  );
}
