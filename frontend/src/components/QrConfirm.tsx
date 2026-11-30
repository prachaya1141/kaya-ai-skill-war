import { useEffect, useRef, useState } from "react";
import jsQR from "jsqr";
import { Button } from "./ui";
import { CameraIcon, QrIcon } from "./icons";

export type SimPos = "at_pin" | "far_300m" | "gps";
export interface QrSubmit { code: string; lat: number; lng: number; simulated_position: SimPos }
interface Props {
  expectedPrefix: "YK1" | "YKD1";
  onSubmit: (p: QrSubmit) => Promise<void>;
  /** พิกัดหมุดของจุด ใช้คำนวณตำแหน่งจำลอง */
  target?: { lat: number; lng: number };
}
const CODE_RE = /^[A-HJ-NP-Z2-9]{6}$/;

/** แยกรหัส 6 ตัวจากข้อความ QR เต็ม (PREFIX:id:code6) หรือรหัสล้วน คืน error ภาษาไทยถ้าไม่ถูก */
function parse(raw: string, prefix: string): { code?: string; error?: string } {
  const t = raw.trim().toUpperCase();
  if (!t) return { error: "ยังไม่ได้ใส่รหัส สแกน QR หรือพิมพ์รหัส 6 ตัว" };
  if (t.includes(":")) {
    const [p, , c] = t.split(":");
    if (p !== prefix) return { error: `QR นี้ไม่ใช่ของงานประเภทนี้ (ต้องขึ้นต้นด้วย ${prefix}) ให้ขอ QR ที่ถูกต้องจากอีกฝ่าย` };
    if (!c || !CODE_RE.test(c)) return { error: "รูปแบบ QR ไม่ถูกต้อง ลองสแกนใหม่หรือพิมพ์รหัส 6 ตัว" };
    return { code: c };
  }
  if (!CODE_RE.test(t)) return { error: "รหัสต้องเป็นตัวอักษรหรือตัวเลข 6 ตัว (ไม่มี 0 O 1 I)" };
  return { code: t };
}
const M_PER_DEG = 111_320;

export default function QrConfirm({ expectedPrefix, onSubmit, target }: Props) {
  const [text, setText] = useState("");
  const [pos, setPos] = useState<SimPos>(target ? "at_pin" : "gps");
  const [cam, setCam] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const video = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (!cam) return;
    let stop = false, stream: MediaStream | null = null, raf = 0;
    const canvas = document.createElement("canvas");
    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
        const v = video.current; if (!v || stop) return;
        v.srcObject = stream; await v.play();
        const tick = () => {
          if (stop) return;
          if (v.videoWidth) {
            canvas.width = v.videoWidth; canvas.height = v.videoHeight;
            const ctx = canvas.getContext("2d", { willReadFrequently: true })!;
            ctx.drawImage(v, 0, 0);
            const r = jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height);
            if (r?.data) { setText(r.data); setCam(false); return; }
          }
          raf = requestAnimationFrame(tick);
        };
        tick();
      } catch {
        setErr("เปิดกล้องไม่ได้ อนุญาตการใช้กล้องในเบราว์เซอร์ หรือแนบรูป QR / พิมพ์รหัสแทน");
        setCam(false);
      }
    })();
    return () => { stop = true; cancelAnimationFrame(raf); stream?.getTracks().forEach((t) => t.stop()); };
  }, [cam]);

  const onFile = (f?: File) => {
    if (!f) return;
    const img = new Image();
    const url = URL.createObjectURL(f);
    img.onload = () => {
      const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
      const ctx = c.getContext("2d")!; ctx.drawImage(img, 0, 0);
      const r = jsQR(ctx.getImageData(0, 0, c.width, c.height).data, c.width, c.height);
      URL.revokeObjectURL(url);
      if (r?.data) { setText(r.data); setErr(null); } else setErr("อ่าน QR จากรูปไม่ได้ ถ่ายให้ชัดขึ้นหรือพิมพ์รหัส 6 ตัวแทน");
    };
    img.onerror = () => { URL.revokeObjectURL(url); setErr("เปิดไฟล์รูปไม่ได้ ลองรูปอื่น"); };
    img.src = url;
  };

  const submit = async () => {
    const { code, error } = parse(text, expectedPrefix);
    if (!code) { setErr(error!); return; }
    setErr(null); setBusy(true);
    try {
      let lat = target?.lat ?? 0, lng = target?.lng ?? 0;
      if (pos === "far_300m" && target) lat = target.lat + 300 / M_PER_DEG;
      if (pos === "gps") {
        const g = await new Promise<GeolocationPosition>((res, rej) => {
          if (!navigator.geolocation) rej(new Error("no"));
          navigator.geolocation.getCurrentPosition(res, rej, { enableHighAccuracy: true, timeout: 10000 });
        }).catch(() => null);
        if (!g) { setErr("อ่านตำแหน่ง GPS ไม่ได้ อนุญาตตำแหน่งในเบราว์เซอร์ หรือเลือกตำแหน่งจำลอง"); setBusy(false); return; }
        lat = g.coords.latitude; lng = g.coords.longitude;
      }
      await onSubmit({ code, lat, lng, simulated_position: pos });
    } catch (e: any) {
      setErr(e?.detail ?? e?.message ?? "ยืนยันไม่สำเร็จ ลองใหม่อีกครั้ง");
    } finally { setBusy(false); }
  };

  const opts: [SimPos, string][] = [["at_pin", "จำลอง: อยู่ที่หมุด"], ["far_300m", "จำลอง: ห่าง 300 ม."], ["gps", "GPS จริง"]];
  return (
    <div data-testid="qr-confirm" className="space-y-3">
      {cam && <video ref={video} playsInline muted className="w-full rounded-2xl bg-black aspect-square object-cover" />}
      <div className="grid grid-cols-2 gap-2">
        <Button type="button" variant="secondary" className="!py-4" onClick={() => { setErr(null); setCam((c) => !c); }}>
          <span className="inline-flex items-center gap-2"><CameraIcon />{cam ? "ปิดกล้อง" : "สแกนด้วยกล้อง"}</span>
        </Button>
        <label className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white py-4 font-medium text-slate-700 cursor-pointer">
          <QrIcon />แนบรูป QR
          <input type="file" accept="image/*" className="hidden" onChange={(e) => { onFile(e.target.files?.[0]); e.target.value = ""; }} />
        </label>
      </div>
      <input
        value={text} onChange={(e) => setText(e.target.value)} placeholder={`พิมพ์รหัส 6 ตัว หรือ ${expectedPrefix}:…`}
        autoCapitalize="characters" autoComplete="off" aria-label="รหัสยืนยัน"
        className="w-full rounded-xl border border-slate-300 px-4 py-4 text-lg tracking-widest text-center uppercase"
      />
      <div role="radiogroup" aria-label="ตำแหน่งรถ" className="grid gap-2">
        {opts.map(([v, l]) => (
          <button key={v} type="button" role="radio" aria-checked={pos === v} onClick={() => setPos(v)}
            disabled={v !== "gps" && !target}
            className={`rounded-xl border px-4 py-3 text-left disabled:opacity-40 ${pos === v ? "border-emerald-600 bg-emerald-50 text-emerald-800 font-medium" : "border-slate-300 bg-white text-slate-700"}`}>
            {l}
          </button>
        ))}
      </div>
      {err && <div role="alert" className="rounded-xl bg-red-50 text-red-700 border border-red-200 p-3 text-sm">{err}</div>}
      <Button type="button" className="w-full !py-4 text-lg" disabled={busy} onClick={submit}>{busy ? "กำลังยืนยัน..." : "ยืนยัน"}</Button>
    </div>
  );
}
