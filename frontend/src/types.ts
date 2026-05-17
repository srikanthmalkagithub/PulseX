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

export type LiveStatusSource = "kite_polling" | "mock" | "unknown";

export interface LiveStatusData {
  running: boolean;
  live_ticks_seen: number;
  live_sealed_candles_seen: number;
  last_tick_time: string | null;
  last_candle_time: string | null;
  live_tick_age_seconds: number | null;
  stale_data: boolean;
  stale_threshold_seconds: number;
  live_last_error: string | null;
  source: LiveStatusSource;
}

export interface LiveStatusEnvelope {
  available: boolean;
  message: string;
  data: LiveStatusData | null;
}

export interface LiveStatusFetchResult {
  status: LiveStatusEnvelope;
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

export type ConfidenceTier = "LOW" | "MEDIUM" | "HIGH";

/** Server-built chart marker (M7); do not infer from snapshot on the client. */
export interface ChartMarker {
  time: string;
  position: ChartMarkerPosition;
  shape: ChartMarkerShape;
  label: string;
  decision_type: string;
  confidence: number;
  confidence_tier?: ConfidenceTier;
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
  /** M22: swing pivot strength tier (optional on older payloads). */
  confidence_tier?: ConfidenceTier;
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
  /** M22: displacement-quality tier (optional on older payloads). */
  confidence_tier?: ConfidenceTier;
  evidence: unknown[];
}

/** M13: backend supply/demand zone (observations only). */
export type ChartStructureZoneType = "supply" | "demand";
export type ChartStructureZoneStatus = "active" | "broken";

export interface ChartStructureZone {
  zone_id: string;
  type: ChartStructureZoneType;
  start_time: string;
  end_time: string;
  low: number;
  high: number;
  source_swing_time: string;
  source_label: ChartStructureLabel | null;
  confidence: number;
  confidence_tier?: ConfidenceTier;
  status: ChartStructureZoneStatus;
  evidence: unknown[];
}

/** M15: backend liquidity sweep event (observations only). */
export type ChartStructureLiquidityEventType = "liquidity_sweep";
export type ChartStructureLiquidityEventDirection = "bullish" | "bearish";
export type ChartStructureLiquidityEventSource = "swing" | "zone";

export interface ChartStructureLiquidityEvent {
  time: string;
  type: ChartStructureLiquidityEventType;
  direction: ChartStructureLiquidityEventDirection;
  swept_level: number;
  source: ChartStructureLiquidityEventSource;
  source_time: string;
  confidence: number;
  confidence_tier?: ConfidenceTier;
  evidence: unknown[];
}

/** Versioned `structure` from `GET /api/pulsex/chart` (v2+ transitions, v3+ zones, v4+ liquidity). */
export interface ChartStructureBlock {
  schema: string;
  swing_left: number;
  swing_right: number;
  observations: ChartStructureObservation[];
  /** M11+; absent on older payloads — treat as []. */
  transitions?: ChartStructureTransition[];
  /** M13+; absent on older payloads — treat as []. */
  zones?: ChartStructureZone[];
  /** M15+; absent on older payloads — treat as []. */
  liquidity_events?: ChartStructureLiquidityEvent[];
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
