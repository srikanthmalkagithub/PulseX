import type {
  ChartFetchResult,
  ChartPayload,
  ChartPayloadEnvelope,
  ChartStructureBlock,
  ChartStructureLiquidityEvent,
  ChartStructureLiquidityEventDirection,
  ChartStructureLiquidityEventSource,
  ChartStructureLiquidityEventType,
  ChartStructureLabel,
  ChartStructureObservation,
  ChartStructureTransition,
  ChartStructureTransitionDirection,
  ChartStructureTransitionType,
  ChartStructureZone,
  ChartStructureZoneStatus,
  ChartStructureZoneType,
} from "./types";

const chartPreferredUrls = [
  "http://127.0.0.1:8000/api/pulsex/chart",
  "/api/pulsex/chart",
];

const configuredChartUrl = import.meta.env.VITE_PULSEX_CHART_URL as string | undefined;
const CHART_URLS = configuredChartUrl ? [configuredChartUrl, ...chartPreferredUrls] : chartPreferredUrls;

const STRUCTURE_LABELS: ReadonlySet<string> = new Set(["HH", "HL", "LH", "LL"]);
const TRANSITION_TYPES: ReadonlySet<string> = new Set(["BOS", "CHOCH"]);
const TRANSITION_DIRECTIONS: ReadonlySet<string> = new Set(["bullish", "bearish"]);
const ZONE_TYPES: ReadonlySet<string> = new Set(["supply", "demand"]);
const ZONE_STATUSES: ReadonlySet<string> = new Set(["active", "broken"]);
const LIQUIDITY_EVENT_TYPES: ReadonlySet<string> = new Set(["liquidity_sweep"]);
const LIQUIDITY_EVENT_DIRECTIONS: ReadonlySet<string> = new Set(["bullish", "bearish"]);
const LIQUIDITY_EVENT_SOURCES: ReadonlySet<string> = new Set(["swing", "zone"]);

function isChartPayload(value: unknown): value is ChartPayload {
  if (!value || typeof value !== "object") return false;
  const v = value as Record<string, unknown>;
  if (!Array.isArray(v.candles)) return false;
  if (v.overlays !== undefined && !Array.isArray(v.overlays)) return false;
  if (v.markers !== undefined && !Array.isArray(v.markers)) return false;
  return true;
}

function normalizeStructureObservation(raw: unknown): ChartStructureObservation | null {
  if (!raw || typeof raw !== "object") return null;
  const o = raw as Record<string, unknown>;
  if (typeof o.candle_index !== "number" || !Number.isFinite(o.candle_index)) return null;
  if (typeof o.time !== "string" || !o.time.length) return null;
  if (o.kind !== "swing_high" && o.kind !== "swing_low") return null;
  if (typeof o.price !== "number" || !Number.isFinite(o.price)) return null;
  let label: ChartStructureLabel | null = null;
  if (o.label != null) {
    if (typeof o.label !== "string" || !STRUCTURE_LABELS.has(o.label)) return null;
    label = o.label as ChartStructureLabel;
  }
  return {
    candle_index: o.candle_index,
    time: o.time,
    kind: o.kind,
    price: o.price,
    label,
  };
}

function normalizeEvidence(raw: unknown): unknown[] {
  if (!Array.isArray(raw)) return [];
  return raw;
}

function normalizeStructureZone(raw: unknown): ChartStructureZone | null {
  if (!raw || typeof raw !== "object") return null;
  const z = raw as Record<string, unknown>;
  if (typeof z.zone_id !== "string" || !z.zone_id.length) return null;
  if (typeof z.type !== "string" || !ZONE_TYPES.has(z.type)) return null;
  if (typeof z.start_time !== "string" || !z.start_time.length) return null;
  if (typeof z.end_time !== "string" || !z.end_time.length) return null;
  if (typeof z.low !== "number" || !Number.isFinite(z.low)) return null;
  if (typeof z.high !== "number" || !Number.isFinite(z.high)) return null;
  if (z.high < z.low) return null;
  if (typeof z.source_swing_time !== "string") return null;
  if (typeof z.status !== "string" || !ZONE_STATUSES.has(z.status)) return null;
  if (typeof z.confidence !== "number" || !Number.isFinite(z.confidence)) return null;
  let source_label: ChartStructureLabel | null = null;
  if (z.source_label != null) {
    if (typeof z.source_label !== "string" || !STRUCTURE_LABELS.has(z.source_label)) return null;
    source_label = z.source_label as ChartStructureLabel;
  }
  return {
    zone_id: z.zone_id,
    type: z.type as ChartStructureZoneType,
    start_time: z.start_time,
    end_time: z.end_time,
    low: z.low,
    high: z.high,
    source_swing_time: z.source_swing_time,
    source_label,
    confidence: z.confidence,
    status: z.status as ChartStructureZoneStatus,
    evidence: normalizeEvidence(z.evidence),
  };
}

function normalizeStructureTransition(raw: unknown): ChartStructureTransition | null {
  if (!raw || typeof raw !== "object") return null;
  const t = raw as Record<string, unknown>;
  if (typeof t.time !== "string" || !t.time.length) return null;
  if (typeof t.type !== "string" || !TRANSITION_TYPES.has(t.type)) return null;
  if (typeof t.direction !== "string" || !TRANSITION_DIRECTIONS.has(t.direction)) return null;
  if (typeof t.broken_level !== "number" || !Number.isFinite(t.broken_level)) return null;
  if (typeof t.source_swing_time !== "string") return null;
  if (typeof t.confidence !== "number" || !Number.isFinite(t.confidence)) return null;
  return {
    time: t.time,
    type: t.type as ChartStructureTransitionType,
    direction: t.direction as ChartStructureTransitionDirection,
    broken_level: t.broken_level,
    source_swing_time: t.source_swing_time,
    confidence: t.confidence,
    evidence: normalizeEvidence(t.evidence),
  };
}

function normalizeStructureLiquidityEvent(raw: unknown): ChartStructureLiquidityEvent | null {
  if (!raw || typeof raw !== "object") return null;
  const e = raw as Record<string, unknown>;
  if (typeof e.time !== "string" || !e.time.length) return null;
  if (typeof e.type !== "string" || !LIQUIDITY_EVENT_TYPES.has(e.type)) return null;
  if (typeof e.direction !== "string" || !LIQUIDITY_EVENT_DIRECTIONS.has(e.direction)) return null;
  if (typeof e.swept_level !== "number" || !Number.isFinite(e.swept_level)) return null;
  if (typeof e.source !== "string" || !LIQUIDITY_EVENT_SOURCES.has(e.source)) return null;
  if (typeof e.source_time !== "string") return null;
  if (typeof e.confidence !== "number" || !Number.isFinite(e.confidence)) return null;
  return {
    time: e.time,
    type: e.type as ChartStructureLiquidityEventType,
    direction: e.direction as ChartStructureLiquidityEventDirection,
    swept_level: e.swept_level,
    source: e.source as ChartStructureLiquidityEventSource,
    source_time: e.source_time,
    confidence: e.confidence,
    evidence: normalizeEvidence(e.evidence),
  };
}

/** Best-effort parse; returns null if shape is wrong or observations fail validation (chart still usable). */
export function normalizeChartStructure(raw: unknown): ChartStructureBlock | null {
  if (raw === undefined || raw === null) return null;
  if (typeof raw !== "object") return null;
  const s = raw as Record<string, unknown>;
  if (typeof s.schema !== "string") return null;
  if (typeof s.swing_left !== "number" || !Number.isFinite(s.swing_left)) return null;
  if (typeof s.swing_right !== "number" || !Number.isFinite(s.swing_right)) return null;
  if (!Array.isArray(s.observations)) return null;
  const observations: ChartStructureObservation[] = [];
  for (const item of s.observations) {
    const obs = normalizeStructureObservation(item);
    if (obs) observations.push(obs);
  }
  const transitions: ChartStructureTransition[] = [];
  if (Array.isArray(s.transitions)) {
    for (const item of s.transitions) {
      const tr = normalizeStructureTransition(item);
      if (tr) transitions.push(tr);
    }
  }
  const zones: ChartStructureZone[] = [];
  if (Array.isArray(s.zones)) {
    for (const item of s.zones) {
      const zn = normalizeStructureZone(item);
      if (zn) zones.push(zn);
    }
  }
  const liquidity_events: ChartStructureLiquidityEvent[] = [];
  if (Array.isArray(s.liquidity_events)) {
    for (const item of s.liquidity_events) {
      const evt = normalizeStructureLiquidityEvent(item);
      if (evt) liquidity_events.push(evt);
    }
  }
  return {
    schema: s.schema,
    swing_left: s.swing_left,
    swing_right: s.swing_right,
    observations,
    transitions,
    zones,
    liquidity_events,
  };
}

async function fetchChartFrom(url: string): Promise<ChartPayload | null> {
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    return null;
  }
  const body = (await response.json()) as unknown;
  if (!body || typeof body !== "object") {
    return null;
  }
  const envelope = body as Partial<ChartPayloadEnvelope>;
  if ("available" in envelope && envelope.available === true && envelope.data != null && isChartPayload(envelope.data)) {
    const data = envelope.data as ChartPayload;
    return {
      ...data,
      overlays: data.overlays ?? [],
      markers: data.markers ?? [],
      structure: normalizeChartStructure(data.structure as unknown),
    };
  }
  return null;
}

/**
 * Best-effort chart fetch; returns chart: null if no endpoint has usable data (no throw).
 */
export async function fetchLatestChart(): Promise<ChartFetchResult> {
  for (const url of CHART_URLS) {
    try {
      const chart = await fetchChartFrom(url);
      if (chart && chart.candles.length > 0) {
        return { chart, sourceUrl: url };
      }
    } catch {
      /* try next */
    }
  }
  return { chart: null, sourceUrl: CHART_URLS[0] ?? "/api/pulsex/chart" };
}

export function getChartApiUrls(): string[] {
  return [...CHART_URLS];
}
