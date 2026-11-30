import { useState } from "react";
import Shell from "../../components/Shell";
import AiTrace from "../../components/AiTrace";
import { AiBadge, Button, Card, ErrorBox, Loading } from "../../components/ui";
import { api } from "../../lib/api";
import { useLoad } from "../../lib/hooks";
import { baht, kg } from "../../lib/format";
import type { Meta } from "../../lib/types";
import type { AssistedBag, AssistedConfirmed, AssistedMember, AssistedResult } from "../../lib/types/B-admin";

const SIZES = [["S", "เล็ก"], ["M", "กลาง"], ["L", "ใหญ่"]] as const;
const field = "w-full rounded-xl border-2 border-slate-400 px-4 py-3 text-xl bg-white";

export default function AdminSettings() {
  const meta = useLoad<Meta>("/api/meta");
  const members = useLoad<AssistedMember[]>("/api/admin/assisted/members");
  const [memberId, setMemberId] = useState<number | "">("");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [res, setRes] = useState<AssistedResult | null>(null);
  const [bags, setBags] = useState<AssistedBag[]>([]);
  const [date, setDate] = useState("");
  const [win, setWin] = useState<number | "">("");
  const [done, setDone] = useState<AssistedConfirmed | null>(null);

  const mats = meta.data?.materials ?? [];
  const nameOf = (c: string) => mats.find((m) => m.code === c)?.name_th ?? c;
  const member = members.data?.find((m) => m.id === memberId);

  const reset = () => { setRes(null); setBags([]); setDate(""); setWin(""); setErr(""); };
  const propose = async () => {
    setBusy(true); setErr(""); setDone(null);
    try {
      const r = await api.post<AssistedResult>("/api/admin/assisted/propose", { text, member_id: memberId || null });
      setRes(r); setBags(r.proposal.bags);
      setDate(r.proposal.pickup_date ?? meta.data?.today ?? "");
      setWin(r.proposal.window_id ?? "");
    } catch (e: any) { setErr(e?.detail ?? "ส่งข้อความไม่สำเร็จ ลองใหม่อีกครั้ง"); }
    setBusy(false);
  };
  const confirm = async () => {
    if (!res) return;
    setBusy(true); setErr("");
    try {
      const r = await api.post<AssistedConfirmed>("/api/admin/assisted/confirm", {
        member_id: memberId || null, pickup_date: date || null, window_id: win || null, bags,
        trace_id: res.trace_id, ai_mode: res.mode === "manual" ? null : res.mode,
      });
      setDone(r); reset(); setText("");
    } catch (e: any) { setErr(e?.detail ?? "สร้างคำขอไม่สำเร็จ ตรวจข้อมูลแล้วลองใหม่"); }
    setBusy(false);
  };
  const setCount = (bi: number, mi: number, n: number) =>
    setBags(bags.map((b, i) => i !== bi ? b : { ...b, items: b.items.map((it, j) => j === mi ? { ...it, count: Math.max(0, n) } : it) }));
  const addItem = (bi: number) =>
    setBags(bags.map((b, i) => i !== bi ? b : { ...b, items: [...b.items, { material: mats[0]?.code ?? "PET", count: 1 }] }));
  const setMat = (bi: number, mi: number, code: string) =>
    setBags(bags.map((b, i) => i !== bi ? b : { ...b, items: b.items.map((it, j) => j === mi ? { ...it, material: code } : it) }));

  return (
    <Shell role="admin" title="แจ้งรับแทนสมาชิก">
      <div data-testid="page-admin-settings" className="max-w-3xl mx-auto p-4 space-y-5 text-xl leading-relaxed">
        <p className="text-slate-700">สำหรับเจ้าหน้าที่หรืออาสาสมัคร: พิมพ์หรือวางสิ่งที่สมาชิกบอกทางโทรศัพท์ AI จะเสนอคำขอให้ตรวจ ระบบจะยังไม่สร้างคำขอจนกว่าคุณกดยืนยัน</p>

        {done && (
          <Card className="border-2 border-emerald-600 bg-emerald-50">
            <p className="text-2xl font-semibold">✔ สร้างคำขอ #{done.id} แล้ว</p>
            <p>แจ้งรับแทนโดย {done.entered_by} · {done.units} หน่วย · ประมาณ {kg(done.est_kg)} · {baht(done.est_value)}</p>
          </Card>
        )}

        <Card className="space-y-3">
          <label className="block font-semibold" htmlFor="member">1. เลือกสมาชิก</label>
          {members.loading ? <Loading /> : members.error ? <ErrorBox error={String(members.error)} onRetry={members.reload} /> : (
            <select id="member" data-testid="assisted-member" className={field} value={memberId} onChange={(e) => setMemberId(e.target.value ? Number(e.target.value) : "")}>
              <option value="">— เลือกสมาชิก —</option>
              {members.data?.map((m) => <option key={m.id} value={m.id}>{m.display_name}{m.phone ? ` · ${m.phone}` : ""}</option>)}
            </select>
          )}
          {member && !member.has_location && <p className="text-red-700 font-semibold">⚠ สมาชิกคนนี้ยังไม่มีพิกัดบ้าน ต้องให้ปักหมุดก่อนจึงจะสร้างคำขอได้</p>}
          {member?.address && <p className="text-slate-600">ที่อยู่ในระบบ: {member.address}</p>}
          <label className="block font-semibold" htmlFor="said">2. สิ่งที่สมาชิกพูด</label>
          <textarea id="said" data-testid="assisted-text" className={`${field} min-h-48`} value={text} onChange={(e) => setText(e.target.value)}
            placeholder="เช่น ยายมีขวดน้ำสองถุง กล่องอีกถุง ขอให้มารับพรุ่งนี้ช่วงบ่าย" />
          <Button data-testid="assisted-propose" className="w-full text-2xl py-4" onClick={propose} disabled={busy || text.trim().length < 3}>
            {busy && !res ? "AI กำลังอ่าน..." : "ให้ AI ช่วยอ่านและเสนอคำขอ"}
          </Button>
        </Card>

        {err && <ErrorBox error={err} />}

        {res && (
          <>
            <AiTrace traceId={res.trace_id} steps={res.steps} />
            {res.mode === "manual" && (
              <Card className="border-2 border-amber-500 bg-amber-50">
                <p className="font-semibold">โหมดกรอกเอง: AI ใช้ไม่ได้ในตอนนี้</p>
                <p>{res.error}</p>
                <Button variant="secondary" className="mt-2" onClick={() => setBags([...bags, { size: "M", items: [] }])}>+ เพิ่มถุง</Button>
              </Card>
            )}
            <Card className="space-y-4" >
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-2xl font-semibold">คำขอที่เสนอ (ตรวจและแก้ได้)</h2>
                <AiBadge source={res.mode} />
              </div>
              {bags.length === 0 && <p className="text-slate-600">ยังไม่มีถุง กด “เพิ่มถุง” เพื่อกรอกเอง</p>}
              {bags.map((b, bi) => (
                <div key={bi} className="rounded-xl border-2 border-slate-300 p-3 space-y-2">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold">ถุงที่ {bi + 1}</span>
                    <select className="rounded-lg border-2 border-slate-400 px-3 py-2" value={b.size}
                      onChange={(e) => setBags(bags.map((x, i) => i === bi ? { ...x, size: e.target.value as AssistedBag["size"] } : x))}>
                      {SIZES.map(([v, l]) => <option key={v} value={v}>ขนาด{l}</option>)}
                    </select>
                    <Button variant="ghost" onClick={() => setBags(bags.filter((_, i) => i !== bi))}>ลบถุง</Button>
                  </div>
                  {b.items.map((it, mi) => (
                    <div key={mi} className="flex items-center gap-2">
                      <select className="flex-1 rounded-lg border-2 border-slate-400 px-3 py-2" value={it.material} onChange={(e) => setMat(bi, mi, e.target.value)}>
                        {mats.map((m) => <option key={m.code} value={m.code}>{m.name_th}</option>)}
                      </select>
                      <input type="number" min={0} className="w-24 rounded-lg border-2 border-slate-400 px-3 py-2 text-center" value={it.count}
                        onChange={(e) => setCount(bi, mi, Number(e.target.value))} aria-label={`จำนวนชิ้น ${nameOf(it.material)}`} />
                      <span>ชิ้น</span>
                    </div>
                  ))}
                  <Button variant="secondary" onClick={() => addItem(bi)}>+ เพิ่มวัสดุ</Button>
                </div>
              ))}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold" htmlFor="d">วันนัดรับ</label>
                  <select id="d" className={field} value={date} onChange={(e) => setDate(e.target.value)}>
                    {meta.data?.dates.map((d) => <option key={d.date} value={d.date}>{d.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block font-semibold" htmlFor="w">ช่วงเวลา</label>
                  <select id="w" className={field} value={win} onChange={(e) => setWin(e.target.value ? Number(e.target.value) : "")}>
                    <option value="">— เลือกช่วงเวลา —</option>
                    {meta.data?.windows.map((w) => <option key={String(w.id)} value={Number(w.id)}>{w.label ?? `${w.start}–${w.end}`} น.</option>)}
                  </select>
                </div>
              </div>
              {res.proposal.address_hint && <p className="text-slate-600">ที่อยู่ที่สมาชิกพูด (ให้เทียบกับที่อยู่ในระบบ): {res.proposal.address_hint}</p>}
              {res.advice.text && (
                <div className="rounded-xl bg-sky-50 border-2 border-sky-400 p-4 space-y-2" data-testid="assisted-advice">
                  <div className="flex items-center gap-2 flex-wrap"><h3 className="text-2xl font-semibold">🗣 อ่านให้สมาชิกฟัง</h3><AiBadge source={res.advice.source} /></div>
                  <p>{res.advice.text}</p>
                  <ul className="list-disc pl-6 space-y-1">
                    {res.advice.items.map((a) => <li key={a.material}><b>{a.name_th ?? nameOf(a.material)}:</b> {a.advice}</li>)}
                  </ul>
                  {res.advice.note && <p className="text-sm text-slate-600">{res.advice.note}</p>}
                </div>
              )}
              <p className="text-slate-600 text-base">ยอดประมาณและหน่วยคำนวณโดยระบบหลังกดยืนยัน (ไม่ใช่ตัวเลขจาก AI)</p>
              <div className="flex gap-3">
                <Button data-testid="assisted-confirm" className="flex-1 text-2xl py-4" onClick={confirm}
                  disabled={busy || !memberId || !win || bags.every((b) => b.items.every((i) => i.count < 1))}>
                  ✔ ยืนยันและสร้างคำขอแทนสมาชิก
                </Button>
                <Button variant="secondary" data-testid="assisted-cancel" className="text-2xl py-4" onClick={reset} disabled={busy}>✖ ยกเลิก</Button>
              </div>
              {(!memberId || !win) && <p className="text-amber-800">ต้องเลือกสมาชิกและช่วงเวลาก่อนกดยืนยัน</p>}
            </Card>
          </>
        )}
      </div>
    </Shell>
  );
}
