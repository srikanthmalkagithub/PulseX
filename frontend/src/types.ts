export type RegimeDirection = "BULLISH" | "BEARISH" | "NEUTRAL";

export interface RegimeBlock {
  regime: string;
  direction: RegimeDirection;
  confidence: number;
  reason: string;
}

export interface SetupDiagnostics {
  confidence_band?: "LOW" | "MEDIUM" | "HIGH";
  setup_summary?: string;
  structure_state?: { state?: string };
  level_context?: Record<string, unknown>;
  trend_context?: Record<string, unknown>;
  volatility_context?: Record<string, unknown>;
  [key: string]: unknown;
}

export interface SetupBlock {
  setup_type: string;
  setup_direction: RegimeDirection;
  confidence: number;
  reason: string;
  diagnostics?: SetupDiagnostics;
}

export interface DecisionDiagnostics {
  conflict_filter_enabled?: boolean;
  stability_layer_enabled?: boolean;
  block_reason?: string;
  [key: string]: unknown;
}

export interface DecisionBlock {
  decision: string;
  direction: RegimeDirection;
  confidence: number;
  reason: string;
  diagnostics?: DecisionDiagnostics;
}

export interface SnapshotPayload extends RegimeBlock {
  timestamp: string;
  instrument: string;
  setup?: SetupBlock;
  decision?: DecisionBlock;
  diagnostics?: Record<string, unknown>;
}

export interface SnapshotEnvelope {
  available: boolean;
  message: string;
  data: SnapshotPayload;
}

export interface SnapshotFetchResult {
  snapshot: SnapshotPayload;
  sourceUrl: string;
}

/** Backend chart candle (ISO `time`, same as mock shape). */
export interface ChartCandle {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
  is_sealed?: boolean;
}

export interface ChartOverlayPoint {
  time: string;
  value: number;
}

export type ChartOverlaySeriesId = "vwap" | "ema_20" | "ema_50";

export interface ChartOverlay {
  kind: "line";
  series_id: ChartOverlaySeriesId | string;
  label: string;
  timeframe: string;
  data: ChartOverlayPoint[];
  confidence: number;
  evidence: unknown[];
}

export type ChartMarkerPosition = "aboveBar" | "belowBar";
export type ChartMarkerShape = "arrowUp" | "arrowDown" | "circle";

/** Server-built chart marker (M7); do not infer from snapshot on the client. */
export interface ChartMarker {
  time: string;
  position: ChartMarkerPosition;
  shape: ChartMarkerShape;
  label: string;
  decision_type: string;
  confidence: number;
  reason?: string;
  evidence?: unknown[];
}

/** M9/M10: backend swing labels only; never computed on the client. */
export type ChartStructureLabel = "HH" | "HL" | "LH" | "LL";

export interface ChartStructureObservation {
  candle_index: number;
  time: string;
  kind: "swing_high" | "swing_low";
  price: number;
  label: ChartStructureLabel | null;
}

/** M11: backend BOS / CHoCH transition (observations only). */
export type ChartStructureTransitionType = "BOS" | "CHOCH";
export type ChartStructureTransitionDirection = "bullish" | "bearish";

export interface ChartStructureTransition {
  time: string;
  type: ChartStructureTransitionType;
  direction: ChartStructureTransitionDirection;
  broken_level: number;
  source_swing_time: string;
  confidence: number;
  evidence: unknown[];
}

/** Versioned `structure` from `GET /api/pulsex/chart` (v2+ includes `transitions`). */
export interface ChartStructureBlock {
  schema: string;
  swing_left: number;
  swing_right: number;
  observations: ChartStructureObservation[];
  /** M11+; absent on older payloads — treat as []. */
  transitions?: ChartStructureTransition[];
}

export interface ChartPayload {
  schema_version: string;
  generated_at: string;
  instrument: string;
  timeframe: string;
  candles: ChartCandle[];
  overlays: ChartOverlay[];
  markers: ChartMarker[];
  /** Present on schema ≥ 2026.5 when backend emits structure intelligence. */
  structure?: ChartStructureBlock | null;
  source: string;
  provenance?: Record<string, unknown>;
}

export interface ChartPayloadEnvelope {
  available: boolean;
  message: string;
  data: ChartPayload | null;
}

export interface ChartFetchResult {
  chart: ChartPayload | null;
  sourceUrl: string;
}
