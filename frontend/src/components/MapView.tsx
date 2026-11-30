import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export interface MapMarker { id: string | number; lat: number; lng: number; color?: string; label?: string; popup?: string; caption?: string; shape?: "circle" | "square" | "diamond" }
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
  const [tileFail, setTileFail] = useState(false);
  const pick = useRef(onPick);
  pick.current = onPick;

  useEffect(() => {
    if (!el.current || map.current) return;
    const m = L.map(el.current).setView(center ?? DEFAULT, 13);
    const tl = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(m);
    tl.on("tileerror", () => setTileFail(true));
    tl.on("tileload", () => setTileFail(false));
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
      const lbl = k.label ?? "";
      const shape = k.shape ?? (lbl.length > 2 ? "square" : "circle");
      const radius = shape === "circle" ? "9999px" : shape === "square" ? "6px" : "4px";
      const rot = shape === "diamond" ? "transform:rotate(45deg);" : "";
      const cap = k.caption ?? (k.popup ? k.popup.split("\n")[0].slice(0, 18) : "");
      const esc = (x: string) => x.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]!));
      const icon = L.divIcon({
        className: "",
        html: `<div style="display:flex;align-items:center;gap:4px;width:max-content"><div style="${rot}background:${k.color ?? "#059669"};color:#fff;border:2px solid #fff;border-radius:${radius};min-width:26px;height:26px;display:grid;place-items:center;font-size:12px;font-weight:600;box-shadow:0 1px 4px #0006;padding:0 4px"><span style="${shape === "diamond" ? "transform:rotate(-45deg)" : ""}">${esc(lbl || "●")}</span></div>${cap ? `<span style="background:#fff;color:#0f172a;border:1px solid #cbd5e1;border-radius:6px;font-size:11px;padding:0 4px;box-shadow:0 1px 3px #0003;white-space:nowrap">${esc(cap)}</span>` : ""}</div>`,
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

  return (
    <div>
      <div ref={el} style={{ height }} className="rounded-2xl overflow-hidden border border-slate-200 z-0" />
      {tileFail && (
        <div className="mt-2 rounded-xl border border-amber-300 bg-amber-50 p-2 text-sm text-amber-900" role="status">
          ⚠ โหลดภาพแผนที่ไม่ได้ (อาจไม่มีอินเทอร์เน็ต) ยังใช้งานต่อได้จากรายการนี้
          <ul className="mt-1 list-disc pl-5">
            {markers.map((k) => <li key={k.id}>{[k.label, k.caption ?? k.popup?.split("\n")[0]].filter(Boolean).join(" ")}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}
