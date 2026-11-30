export interface DropItem { material: string; load_kg: number; weighed_kg: number | null; price_per_kg: number | null; amount: number | null }
export interface Dropoff {
  id: number; date: string; vehicle_id: number; vehicle_name?: string; plate?: string;
  partner_id: number; partner_name?: string; partner_kind?: string; lat: number; lng: number; address?: string;
  status: "open" | "arrived" | "received" | "cancelled"; code6: string; load_kg: number; weighed_kg: number | null;
  est_amount: number; amount: number | null; pay_method: string | null; pay_ref: string | null;
  confirmed_at: string | null; confirm_dist_m: number | null; received_at: string | null; partner_ack_at: string | null;
  flags: any[]; is_demo: boolean; items: DropItem[]; request_ids: number[]; qr_text: string;
  requests?: { id: number; address: string; status: string }[];
}
export interface PartnerMe { partner: { id: number; name: string; kind: string; address?: string }; date: string; incoming: Dropoff[]; receipts: Dropoff[]; prices: Record<string, number> }
export const FLAG_TH = (f: any): string => {
  const s = typeof f === "string" ? f : f?.label ?? f?.message ?? f?.code ?? f?.type ?? JSON.stringify(f);
  return String(s);
};
