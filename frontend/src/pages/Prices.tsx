import Shell from "../components/Shell";
import { useAuth } from "../lib/auth";

export default function Prices() {
  const { user } = useAuth();
  return (
    <Shell role={user?.role ?? "member"} title="ราคารับซื้อ">
      <div data-testid="page-prices" className="p-6 text-center text-slate-500">กำลังสร้าง</div>
    </Shell>
  );
}
