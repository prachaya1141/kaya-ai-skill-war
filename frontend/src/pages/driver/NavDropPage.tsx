import { useParams } from "react-router-dom";
import Shell from "../../components/Shell";
import { Card, ErrorBox, Loading } from "../../components/ui";
import { useLoad } from "../../lib/hooks";
import { NavView } from "./NavPage";
import type { Dropoff } from "../../lib/types/B-drop";

export default function DriverNavDrop() {
  const { id } = useParams();
  const { data, error, loading, reload } = useLoad<Dropoff>(id ? `/api/driver/dropoffs/${id}` : null);
  const ok = data && Number.isFinite(Number(data.lat)) && data.lat != null;
  return (
    <Shell role="driver" title="นำทางไปส่งของ">
      <div data-testid="page-driver-nav-drop" className="p-4 space-y-3">
        {loading && <Loading />}
        {error && <ErrorBox error={error} onRetry={reload} />}
        {ok && <Card className="p-3"><NavView target={{ lat: Number(data!.lat), lng: Number(data!.lng), label: data!.partner_name }} /></Card>}
        {!loading && !error && !ok && <div className="text-center text-slate-500 p-6">ไม่พบพิกัดปลายทาง กลับไปหน้าส่งของแล้วลองใหม่</div>}
      </div>
    </Shell>
  );
}
