import { useCallback, useEffect, useRef, useState } from "react";
import { api, getToken } from "./api";

export function useLoad<T>(path: string | null, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(!!path);
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!path) { setData(null); setLoading(false); return; }
    let live = true;
    setLoading(true);
    api.get<T>(path).then((d) => { if (live) { setData(d); setError(null); } })
      .catch((e) => { if (live) setError(e.detail ?? String(e)); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, n, ...deps]);
  const reload = useCallback(() => setN((x) => x + 1), []);
  return { data, error, loading, reload };
}

type Handler = (data: any, event: string) => void;
const listeners = new Map<string, Set<Handler>>();
let es: EventSource | null = null;
let esToken: string | null = null;
const attached = new Set<string>();

function ensureSource() {
  const t = getToken();
  if (!t) return;
  if (es && esToken === t) return;
  es?.close(); attached.clear();
  esToken = t;
  es = new EventSource(`/api/events?token=${encodeURIComponent(t)}`);
}
function attach(ev: string) {
  if (!es || attached.has(ev)) return;
  attached.add(ev);
  es.addEventListener(ev, (m) => {
    let d: any = null;
    try { d = JSON.parse((m as MessageEvent).data); } catch { /* ignore */ }
    listeners.get(ev)?.forEach((h) => h(d, ev));
  });
}
/** EventSource ตัวเดียวต่อแท็บ */
export function useLive(events: string[], handler: Handler) {
  const ref = useRef(handler);
  ref.current = handler;
  const key = events.join(",");
  useEffect(() => {
    ensureSource();
    const h: Handler = (d, e) => ref.current(d, e);
    for (const ev of events) {
      if (!listeners.has(ev)) listeners.set(ev, new Set());
      listeners.get(ev)!.add(h);
      attach(ev);
    }
    return () => {
      for (const ev of events) listeners.get(ev)?.delete(h);
      if ([...listeners.values()].every((s) => s.size === 0)) { es?.close(); es = null; esToken = null; attached.clear(); }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
}
