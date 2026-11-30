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
        <aside className="w-52 shrink-0 bg-slate-950 p-3 flex flex-col gap-1">
          <div className="text-lg font-bold px-2 py-3 text-emerald-400">Khaya</div>
          {items.map((i) => (
            <NavLink key={i.to} to={i.to} end={i.end}
              className={({ isActive }) => `flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${isActive ? "bg-emerald-600 text-white" : "text-slate-300 hover:bg-slate-800"}`}>
              {i.icon}{i.label}
            </NavLink>
          ))}
        </aside>
        <div className="flex-1 min-w-0">
          <header className="flex items-center justify-between px-5 py-3 border-b border-slate-800">
            <h1 className="text-lg font-semibold">{title}</h1>
            <div className="flex items-center gap-3 text-sm">
              <NotificationBell dark /><span>{user?.display_name}</span>
              <button onClick={out} className="text-slate-400 hover:text-white">ออก</button>
            </div>
          </header>
          <main className="p-5">{children}</main>
        </div>
      </div>
    );
  }
  return (
    <div className="min-h-screen max-w-md mx-auto bg-slate-50 flex flex-col">
      <header className="flex items-center justify-between px-4 py-3 bg-white border-b sticky top-0 z-[500]">
        <h1 className="font-semibold">{title}</h1>
        <div className="flex items-center gap-1">
          <NotificationBell />
          <button onClick={out} className="text-sm text-slate-500 px-2">ออก</button>
        </div>
      </header>
      <main className="flex-1 p-4 pb-24">{children}</main>
      <nav className="fixed bottom-0 inset-x-0 max-w-md mx-auto bg-white border-t flex z-[500]">
        {items.map((i) => (
          <NavLink key={i.to} to={i.to} end={i.end}
            className={({ isActive }) => `flex-1 flex flex-col items-center py-2 text-xs ${isActive ? "text-emerald-700" : "text-slate-500"}`}>
            {i.icon}{i.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
