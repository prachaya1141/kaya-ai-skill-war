export type Role = "member" | "driver" | "admin" | "partner";
export interface User {
  id: number; username: string; role: Role; display_name: string;
  member_type?: string | null; phone?: string | null; address?: string | null;
  lat?: number | null; lng?: number | null; vehicle_id?: number | null;
  partner_id?: number | null; points?: number; is_demo?: number | boolean;
}
export interface Material {
  code: string; name_th: string; price_per_kg: number; kg_per_piece: number;
  accepted: number | boolean; factory?: string | null; color?: string | null; sort?: number;
}
export interface Window { id: number | string; start: string; end: string; label?: string }
export interface DateInfo { date: string; label: string; date_th: string; past_windows: (number | string)[] }
export interface Meta {
  materials: Material[]; windows: Window[]; dates: DateInfo[]; today: string;
  depot: { lat: number; lng: number; name?: string };
  partners: unknown[]; criteria: unknown; pay_methods: string[]; ai_mode: string;
}
export interface Notification {
  id: number; kind: string; title: string; body: string; link?: string | null;
  request_id?: number | null; dropoff_id?: number | null; created_at: string; read_at?: string | null;
}
