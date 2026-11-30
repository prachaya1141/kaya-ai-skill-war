export interface FlowItem { material: string; count: number }

export interface TraceStep {
  step: "classify" | "retrieve" | "generate" | string;
  model?: string | null;
  provider?: string | null;
  ms?: number | null;
  duration_ms?: number | null;
  summary?: string | null;
  ok?: boolean | number | null;
  error?: string | null;
}

export interface GuidanceItem { material: string; advice: string; accepted?: boolean; factory?: string | null; est_value?: number }

export interface IntakeBag {
  letter: string; label: string; box: { x: number; y: number; w: number; h: number } | null;
  container_type: string; size: "S" | "M" | "L"; mixed: boolean; count_mode: string; visibility: string;
  items: FlowItem[]; est_kg?: number; prep_advice?: string;
}

export interface IntakeResult {
  trace_id?: string; mode: "ai" | "ai_local" | "mock" | "manual" | string; model?: string;
  photo_id?: number; bags: IntakeBag[]; notes?: string[];
  guidance?: { text?: string; items?: GuidanceItem[] };
  steps?: TraceStep[];
}

/** ถุงที่กำลังแก้ในหน้าแจ้งรับ */
export interface DraftBag {
  key: string; name: string; photo_id?: number; box: IntakeBag["box"]; container_type: string; size: "S" | "M" | "L";
  mixed: boolean; count_mode: string; visibility: string;
  ai_items: FlowItem[] | null; items: FlowItem[]; from_ai: boolean; prep_advice?: string;
}

export interface BagRow {
  id: number; letter: string; label: string; name: string; photo_id?: number | null;
  size: string; mixed: boolean; items: FlowItem[]; ai_items: FlowItem[] | null;
  est_kg: number; accepted: number | null; found?: number | null; actual_kg?: number | null;
}

export interface RequestSummary {
  id: number; date: string; window_id: number; window_start: string; window_end: string;
  status: "pending" | "confirmed" | "picked" | "delivered"; units: number; est_kg: number; est_value: number;
  actual_kg?: number | null; points?: number | null; flags: string[]; is_demo: boolean; bag_count?: number; address?: string;
  created_at: string;
}

export interface RequestDetailT extends RequestSummary {
  code6?: string; qr_text?: string | null; bags: BagRow[]; photo_ids: number[]; trace_id?: string | null;
  member_name?: string; vehicle?: { name: string; plate: string } | null; eta_min?: number | null;
  confirmed_at?: string | null; picked_at?: string | null; delivered_at?: string | null;
  lat: number; lng: number; note?: string | null;
}

export interface TraceRow {
  trace_id: string; created_at: string; user_id?: number | null; total_ms?: number; ok?: boolean; steps: TraceStep[];
}

export interface AiSettings { enabled: boolean; local: boolean; cloud: boolean; collect: boolean; auto_approve: boolean; hints: boolean; fewshot: number }

export interface TrainingSample {
  id: number; photo_id?: number | null; request_id?: number | null; created_at?: string; ai_mode?: string | null; ai_model?: string | null;
  edited?: number | boolean; verified?: number | boolean; approved?: number | boolean; used_count?: number;
  label_json?: any; summary?: string | null;
}
