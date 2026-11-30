import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import type { Role } from "../lib/types";
import { Button, Card, ErrorBox } from "../components/ui";

export const HOME: Record<Role, string> = { member: "/member", driver: "/driver", admin: "/admin", partner: "/partner" };
const QUICK: { username: string; label: string }[] = [
  { username: "member01", label: "สมาชิก (ครัวเรือน)" },
  { username: "company1", label: "สมาชิก (บริษัท)" },
  { username: "driver1", label: "คนขับ คันที่ 1" },
  { username: "driver2", label: "คนขับ คันที่ 2" },
  { username: "admin", label: "ผู้ดูแล" },
  { username: "partner1", label: "คู่ค้า (โรงงาน)" },
  { username: "partner4", label: "คู่ค้า (ร้านรับซื้อ)" },
];

export default function Login() {
  const { user, login, quick } = useAuth();
  const nav = useNavigate();
  const [u, setU] = useState("");
  const [p, setP] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => { if (user) nav(HOME[user.role], { replace: true }); }, [user, nav]);

  const run = async (f: () => Promise<unknown>) => {
    setBusy(true); setErr(null);
    try { await f(); } catch (e: any) { setErr(e.detail ?? "เข้าสู่ระบบไม่สำเร็จ ลองใหม่อีกครั้ง"); }
    setBusy(false);
  };
  const submit = (e: FormEvent) => { e.preventDefault(); run(() => login(u, p)); };

  return (
    <div data-testid="page-login" className="min-h-screen grid place-items-center p-4 bg-emerald-50">
      <div className="w-full max-w-sm space-y-4">
        <h1 className="text-3xl font-bold text-emerald-700 text-center">Khaya</h1>
        <Card>
          <form onSubmit={submit} className="space-y-3">
            <input className="w-full border rounded-xl px-3 py-2" placeholder="ชื่อผู้ใช้" value={u} onChange={(e) => setU(e.target.value)} />
            <input className="w-full border rounded-xl px-3 py-2" type="password" placeholder="รหัสผ่าน" value={p} onChange={(e) => setP(e.target.value)} />
            {err && <ErrorBox error={err} />}
            <Button className="w-full" disabled={busy || !u}>เข้าสู่ระบบ</Button>
          </form>
        </Card>
        <Card>
          <div className="text-sm text-slate-500 mb-2">เข้าใช้งานด่วน (บัญชีตัวอย่าง)</div>
          <div className="grid grid-cols-2 gap-2">
            {QUICK.map((q) => (
              <Button key={q.username} variant="secondary" disabled={busy} onClick={() => run(() => quick(q.username))}>{q.label}</Button>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
