export interface DashCheck { ok: boolean; problems: string[]; notes: string[] }
export interface DashLine { vehicle_id: number; points: [number, number][]; color: string; dashed: boolean; kind: string }
export interface FactoryPin { partner_id: number; name: string; lat: number; lng: number; eta?: string; kg?: number; vehicle_id: number }
export interface DashRow {
  id: number; date: string; window: string; member: string; bags: number; kg: number | null;
  vehicle_id: number | null; vehicle_name?: string | null; seq: number | null; eta?: string | null;
  status: string; status_th: string; flags: string[]; is_demo: boolean; lat?: number | null; lng?: number | null; created_at?: string;
}
export interface DashVehicle { id: number; name: string; plate?: string; color?: string; active: boolean; inactive_reason?: string | null }
export interface Dashboard {
  date: string; has_plan: boolean;
  summary: { stops: number; vehicles_used: number; vehicles_active: number; km: number; baseline_km?: number | null; saved_pct?: number | null; dropped: number };
  checks: DashCheck; lines: DashLine[]; factory_pins: FactoryPin[]; dropped: { id: number; reason: string }[];
  requests: DashRow[]; review: { request_id: number; member: string; flags: string[] }[];
  vehicles: DashVehicle[]; plan: { routes?: { vehicle_id: number; color?: string; stops: { id: number; seq: number; eta?: string; lat: number; lng: number }[] }[] } | null;
}
export interface CommandProposal {
  action: string; vehicle_id: number | null; reason: string; explanation: string; mode: string; date: string;
  steps?: { step: string; model?: string; ms?: number; summary?: string }[]; trace_id?: string | null;
}
export interface CommandProposal2 { explanation_mode?: string; impact?: Record<string, number | boolean> }
export interface FinanceDropoff {
  id: number; partner_name?: string; vehicle_name?: string; status: string; load_kg?: number | null; amount?: number | null;
  est_amount?: number | null; flags: string[]; is_demo: boolean;
}
export interface Finance {
  date: string; received: number; member_value: number; margin: number; on_vehicle_kg: number; received_count: number;
  dropoffs: FinanceDropoff[];
}
export interface AiStatus { provider: string; model: string; ok: boolean; problem: string; fix: string }
