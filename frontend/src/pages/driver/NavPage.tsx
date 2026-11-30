import { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import Shell from "../../components/Shell";
import MapView from "../../components/MapView";
import { Badge, Button, Card, ErrorBox, Loading } from "../../components/ui";
import { NavIcon } from "../../components/icons";
import { useLoad } from "../../lib/hooks";

export interface NavTarget { lat: number; lng: number; label?: string }
type Pt = [number, number];

/** แผนที่นำทางจากตำแหน่งเริ่ม (ไม่ระบุ = ตำแหน่งจริง ถ้าไม่ได้ใช้หมุดโรงจอด) ไปยัง target */
export function NavView({ target, from }: { target: NavTarget; from?: { lat: number; lng: number } }) {
  const [origin, setOrigin] = useState<Pt | null>(from ? [from.lat, from.lng] : null);
  const [line, setLine] = useState<Pt[] | null>(null);
  const [approx, setApprox] = useState(false);
  const [info, setInfo] = useState<{ km: number; min: number } | null>(null);

  useEffect(() => {
    if (from) { setOrigin([from.lat, from.lng]); return; }
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((p) => setOrigin([p.coords.latitude, p.coords.longitude]), () => {}, { timeout: 6000 });
  }, [from?.lat, from?.lng]);

  useEffect(() => {
    if (!origin) { setLine(null); setInfo(null); return; }
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 8000);
    fetch(`https://router.project-osrm.org/route/v1/driving/${origin[1]},${origin[0]};${target.lng},${target.lat}?overview=full&geometries=geojson`, { signal: ctl.signal })
      .then((r) => r.json())
      .then((j) => {
        const r = j?.routes?.[0];
        if (!r) throw new Error("no route");
        setLine(r.geometry.coordinates.map((c: [number, number]) => [c[1], c[0]] as Pt));
        setInfo({ km: r.distance / 1000, min: r.duration / 60 });
        setApprox(false);
      })
      .catch(() => { setLine([origin, [target.lat, target.lng]]); setInfo(null); setApprox(true); })
      .finally(() => clearTimeout(t));
    return () => { ctl.abort(); clearTimeout(t); };
  }, [origin?.[0], origin?.[1], target.lat, target.lng]);

  const markers = useMemo(() => {
    const m = [{ id: "target", lat: target.lat, lng: target.lng, color: "#dc2626", label: "●", popup: target.label }];
    if (origin) m.push({ id: "origin", lat: origin[0], lng: origin[1], color: "#2563eb", label: "รถ", popup: "ตำแหน่งเริ่มต้น" });
    return m;
  }, [target.lat, target.lng, target.label, origin?.[0], origin?.[1]]);
  const lines = useMemo(() => (line ? [{ points: line, color: approx ? "#f59e0b" : "#2563eb", dashed: approx }] : []), [line, approx]);
  const gmaps = `https://www.google.com/maps/dir/?api=1&destination=${target.lat},${target.lng}&travelmode=driving`;

  return (
    <div data-testid="nav-view" className="space-y-3">
      <MapView center={[target.lat, target.lng]} markers={markers} lines={lines} height={360} />
      <div className="flex flex-wrap items-center gap-2 text-sm">
        {target.label && <span className="font-medium">{target.label}</span>}
        {approx && <Badge tone="amber">เส้นทางโดยประมาณ</Badge>}
        {info && <span className="text-slate-600">{info.km.toFixed(1)} กม. · ประมาณ {Math.round(info.min)} นาที</span>}
        {!origin && <span className="text-slate-500">ยังไม่ทราบตำแหน่งรถ แสดงเฉพาะปลายทาง</span>}
      </div>
      <a href={gmaps} target="_blank" rel="noreferrer">
        <Button type="button" className="w-full !py-4"><span className="inline-flex items-center gap-2"><NavIcon />เปิดใน Google Maps</span></Button>
      </a>
    </div>
  );
}

export default function DriverNav() {
  const { id } = useParams();
  const { data, error, loading, reload } = useLoad<any>(id ? `/api/driver/stops/${id}` : null);
  const s = data?.stop ?? data;
  const lat = Number(s?.lat), lng = Number(s?.lng);
  const ok = s && Number.isFinite(lat) && Number.isFinite(lng) && s.lat != null;
  return (
    <Shell role="driver" title="นำทาง">
      <div data-testid="page-driver-nav" className="p-4 space-y-3">
        {loading && <Loading />}
        {error && <ErrorBox error={error} onRetry={reload} />}
        {ok && (
          <Card className="p-3">
            <NavView target={{ lat, lng, label: s.address ?? s.name ?? `จุดที่ ${id}` }} />
          </Card>
        )}
        {!loading && !error && !ok && <div className="text-center text-slate-500 p-6">ไม่พบพิกัดของจุดนี้ กลับไปที่งานวันนี้แล้วลองใหม่</div>}
      </div>
    </Shell>
  );
}
