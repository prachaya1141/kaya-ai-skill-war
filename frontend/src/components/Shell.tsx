import type { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import type { Role } from "../lib/types";
import { HomeIcon, ListIcon, LeafIcon, MapIcon, PlusIcon, SettingsIcon, TruckIcon, UserIcon } from "./icons";
import NotificationBell from "./NotificationBell";

type Item = { to: string; label: string; icon: ReactNode; end?: boolean };
const NAV: Record<Role, Item[]> = {
  member: [
    { to: "/member", label: "หน้าแรก", icon: <HomeIcon />, end: true },
    { to: "/member/new", label: "แจ้งรับ", icon: <PlusIcon /> },
  ],
  driver: [
    { to: "/driver", label: "งานวันนี้", icon: <TruckIcon />, end: true },
    { to: "/driver/deliver", label: "ส่งของ", icon: <LeafIcon /> },
  ],
  partner: [{ to: "/partner", label: "หน้าแรก", icon: <HomeIcon />, end: true }],
  admin: [
    { to: "/admin", label: "ภาพรวม", icon: <HomeIcon />, end: true },
    { to: "/admin/dispatch", label: "จัดรถ", icon: <MapIcon /> },
    { to: "/admin/log", label: "บันทึก", icon: <ListIcon /> },
    { to: "/admin/partners", label: "คู่ค้า", icon: <UserIcon /> },
    { to: "/admin/training", label: "สอน AI", icon: <LeafIcon /> },
    { to: "/admin/impact", label: "ผลลัพธ์", icon: <LeafIcon /> },
    { to: "/admin/demo", label: "เดโม", icon: <TruckIcon /> },
    { to: "/admin/settings", label: "ตั้งค่า", icon: <SettingsIcon /> },
  ],
};

export default function Shell({ role, title, children }: { role: Role; title: string; children: ReactNode }) {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const out = async () => { await logout(); nav("/login"); };
  const items = NAV[role];
  if (role === "admin") {
    return (
      <div className="min-h-screen flex bg-slate-900 text-slate-100">
        <aside className="sticky top-0 h-screen w-56 shrink-0 overflow-y-auto border-r border-slate-800 bg-slate-950 p-3 flex flex-col gap-0.5">
          <div className="px-3 pb-4 pt-3 text-xl font-bold tracking-tight text-emerald-400">Khaya</div>
          {items.map((i) => (
            <NavLink key={i.to} to={i.to} end={i.end}
              className={({ isActive }) => `flex min-h-10 items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition-colors duration-150 ease-out [&>svg]:h-5 [&>svg]:w-5 [&>svg]:shrink-0 ${isActive ? "bg-emerald-700 font-medium text-white" : "text-slate-300 hover:bg-slate-800 hover:text-white"}`}>
              {i.icon}{i.label}
            </NavLink>
          ))}
        </aside>
        <div className="flex-1 min-w-0">
          <header className="sticky top-0 z-[500] flex items-center justify-between gap-4 border-b border-slate-800 bg-slate-900/95 px-6 py-3 backdrop-blur">
            <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
            <div className="flex items-center gap-3 text-sm">
              <NotificationBell dark /><span>{user?.display_name}</span>
              <button onClick={out} className="min-h-10 rounded-lg px-3 text-slate-300 transition-colors hover:bg-slate-800 hover:text-white">ออก</button>
            </div>
          </header>
          <main className="p-6">{children}</main>
        </div>
      </div>
    );
  }
  return (
    <div className="min-h-screen max-w-md mx-auto bg-slate-50 flex flex-col">
      <header className="sticky top-0 z-[500] flex items-center justify-between gap-2 border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur">
        <h1 className="text-lg font-semibold tracking-tight">{title}</h1>
        <div className="flex items-center gap-1">
          <NotificationBell />
          <button onClick={out} className="min-h-11 rounded-lg px-3 text-sm text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900">ออก</button>
        </div>
      </header>
      <main className="flex-1 p-4 pb-24">{children}</main>
      <nav className="fixed bottom-0 inset-x-0 z-[500] mx-auto flex max-w-md border-t border-slate-200 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur">
        {items.map((i) => (
          <NavLink key={i.to} to={i.to} end={i.end}
            className={({ isActive }) => `flex min-h-14 flex-1 flex-col items-center justify-center gap-0.5 py-2 text-xs transition-colors [&>svg]:h-6 [&>svg]:w-6 ${isActive ? "font-semibold text-emerald-800" : "text-slate-600 hover:text-slate-900"}`}>
            {i.icon}{i.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
