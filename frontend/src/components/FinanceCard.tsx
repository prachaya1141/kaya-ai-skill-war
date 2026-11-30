import { Card, DemoBadge, ErrorBox, Loading, Stat } from "./ui";
import { useLive, useLoad } from "../lib/hooks";
import { baht, kg } from "../lib/format";
import type { Finance } from "../lib/types/B-dash";

export default function FinanceCard({ date }: { date: string }) {
  const f = useLoad<Finance>(date ? `/api/admin/finance?date=${date}` : null, [date]);
  useLive(["data_changed", "plan_updated"], () => f.reload());
  const D = f.data;
  const demo = !!D?.dropoffs.some((x) => x.is_demo);
  return (
    <Card>
      <div data-testid="finance-card">
        <div className="font-medium mb-2 flex items-center gap-2">รายรับและส่วนต่าง {demo && <DemoBadge />}</div>
        {f.error && <ErrorBox error={f.error} onRetry={f.reload} />}
        {!D && f.loading && <Loading />}
        {D && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <Stat label="รับจากโรงงานแล้ว" value={baht(D.received)} hint={`${D.received_count} ใบส่งของ`} />
              <Stat label="จ่ายสมาชิก (มูลค่า)" value={baht(D.member_value)} />
              <Stat label="ส่วนต่าง" value={baht(D.margin)} />
              <Stat label="ยังอยู่บนรถ" value={kg(D.on_vehicle_kg)} />
            </div>
            <div className="text-xs text-slate-500 mt-2">คำนวณจากใบส่งของที่คู่ค้ายืนยันรับแล้ว ราคาจากตารางราคาของระบบ</div>
          </>
        )}
      </div>
    </Card>
  );
}
