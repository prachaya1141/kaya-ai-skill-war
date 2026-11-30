import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export interface MapMarker { id: string | number; lat: number; lng: number; color?: string; label?: string; popup?: string }
export interface MapLine { points: [number, number][]; color: string; dashed?: boolean }
interface Props {
  center?: [number, number]; markers: MapMarker[]; lines?: MapLine[];
  focusId?: string | number; onPick?: (lat: number, lng: number) => void; height?: number | string;
}
const DEFAULT: [number, number] = [13.8, 100.57];

export default function MapView({ center, markers, lines = [], focusId, onPick, height = 300 }: Props) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const layer = useRef<L.LayerGroup | null>(null);
  const pick = useRef(onPick);
  pick.current = onPick;

  useEffect(() => {
    if (!el.current || map.current) return;
    const m = L.map(el.current).setView(center ?? DEFAULT, 13);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(m);
    layer.current = L.layerGroup().addTo(m);
    m.on("click", (e) => pick.current?.(e.latlng.lat, e.latlng.lng));
    map.current = m;
    return () => { m.remove(); map.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const g = layer.current, m = map.current;
    if (!g || !m) return;
    g.clearLayers();
    const pts: [number, number][] = [];
    for (const k of markers) {
      const icon = L.divIcon({
        className: "",
        html: `<div style="background:${k.color ?? "#059669"};color:#fff;border:2px solid #fff;border-radius:9999px;min-width:26px;height:26px;display:grid;place-items:center;font-size:12px;font-weight:600;box-shadow:0 1px 4px #0006;padding:0 4px">${k.label ?? ""}</div>`,
        iconSize: [26, 26], iconAnchor: [13, 13],
      });
      const mk = L.marker([k.lat, k.lng], { icon }).addTo(g);
      if (k.popup) { const d = document.createElement("div"); d.textContent = k.popup; mk.bindPopup(d); }
      pts.push([k.lat, k.lng]);
    }
    for (const l of lines) L.polyline(l.points, { color: l.color, weight: 4, dashArray: l.dashed ? "8 8" : undefined }).addTo(g);
    if (pts.length > 1) m.fitBounds(pts, { padding: [30, 30], maxZoom: 16 });
    else if (pts.length === 1) m.setView(pts[0], 15);
    else if (center) m.setView(center, 13);
  }, [markers, lines, center]);

  useEffect(() => {
    const f = markers.find((k) => k.id === focusId);
    if (f && map.current) map.current.setView([f.lat, f.lng], 16);
  }, [focusId, markers]);

  return <div ref={el} style={{ height }} className="rounded-2xl overflow-hidden border border-slate-200 z-0" />;
}
