export interface DriverBagBrief { letter: string; label?: string | null; size?: string | null; found?: number | null; mismatch?: number | null; actual_kg?: number | null }
export interface DriverStop {
  id: number; seq: number | null; eta_min: number | null; status: "pending" | "confirmed" | "picked" | "delivered" | string;
  date: string; date_label: string; window_id: string | number; window_start: string; window_end: string;
  lat: number; lng: number; address: string; units: number; est_kg: number | null; actual_kg: number | null; points: number | null;
  flags: string[]; bag_count: number; bags: DriverBagBrief[]; member_name?: string | null; is_demo: boolean; is_new: boolean;
}
export interface DriverDate { date: string; label: string; count: number; new_count: number }
export interface DriverRouteData {
  date: string; date_label: string; vehicle: { id: number; name: string; plate: string; color: string; active: number } | null;
  stops: DriverStop[]; dates: DriverDate[]; new_count: number;
  plan: { stops?: { id: number; lat: number; lng: number }[]; dropoffs?: { partner_id: number; name: string; lat: number; lng: number }[]; km?: number } | null;
}
export interface DriverBag {
  id: number; letter: string; label?: string | null; name?: string | null; size?: string | null; container_type?: string | null;
  count_mode?: string | null; items: { material: string; count: number }[]; ai_items: unknown[] | null;
  est_kg: number | null; found: number | null; mismatch: number | null; actual_kg: number | null;
}
export interface DriverStopDetail extends Omit<DriverStop, "bags"> {
  bags: DriverBag[]; note?: string | null; confirmed_at?: string | null; confirm_dist_m?: number | null; member_phone?: string | null;
}
