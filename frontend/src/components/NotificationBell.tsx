import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useLive, useLoad } from "../lib/hooks";
import type { Notification } from "../lib/types";
import { BellIcon } from "./icons";

export default function NotificationBell({ dark = false }: { dark?: boolean }) {
  const { data, reload } = useLoad<Notification[] | { items: Notification[] }>("/api/notifications");
  const [open, setOpen] = useState(false);
  const nav = useNavigate();
  useLive(["notify"], () => reload());
  const list: Notification[] = Array.isArray(data) ? data : data?.items ?? [];
  const unread = list.filter((n) => !n.read_at).length;
  const toggle = async () => {
    const o = !open; setOpen(o);
    if (o && unread) { try { await api.post("/api/notifications/read", {}); reload(); } catch { /* ignore */ } }
  };
  return (
    <div className="relative">
      <button onClick={toggle} aria-label="การแจ้งเตือน" className={`relative p-2 rounded-lg ${dark ? "text-slate-200" : "text-slate-700"}`}>
        <BellIcon />
        {unread > 0 && <span className="absolute -top-0.5 -right-0.5 bg-red-600 text-white text-[10px] rounded-full min-w-4 h-4 px-1 grid place-items-center">{unread}</span>}
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-72 max-h-96 overflow-auto rounded-xl bg-white text-slate-900 border shadow-lg z-[1000]">
          {list.length === 0 && <div className="p-4 text-sm text-slate-500">ยังไม่มีการแจ้งเตือน</div>}
          {list.map((n) => (
            <button key={n.id} onClick={() => { setOpen(false); if (n.link) nav(n.link); }} className="block w-full text-left p-3 border-b last:border-0 hover:bg-slate-50">
              <div className="text-sm font-medium">{n.title}</div><div className="text-xs text-slate-500">{n.body}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
