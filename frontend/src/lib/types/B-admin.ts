export interface AssistedMember { id: number; display_name: string; phone?: string | null; address?: string | null; has_location: boolean }
export interface AssistedItem { material: string; count: number }
export interface AssistedBag { size: "S" | "M" | "L"; items: AssistedItem[] }
export interface AssistedProposal {
  member_id: number | null; bags: AssistedBag[]; pickup_date: string | null; window_id: number | null;
  address_hint: string; units: number; est_kg: number; est_value: number;
}
export interface AssistedResult {
  trace_id: string; mode: "ai" | "ai_local" | "mock" | "manual"; error: string;
  steps: { step: string; model?: string; ms?: number; summary?: string; mode?: string }[];
  proposal: AssistedProposal;
  advice: { text: string; items: { material: string; name_th?: string; advice: string }[]; source: "ai" | "ai_local" | "mock" | "rules" | "manual"; note: string };
}
export interface AssistedConfirmed { id: number; entered_by: string; units: number; est_kg: number; est_value: number; date: string }
