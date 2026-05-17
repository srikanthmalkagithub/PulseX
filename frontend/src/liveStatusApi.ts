import type { LiveStatusData, LiveStatusEnvelope, LiveStatusFetchResult, LiveStatusSource } from "./types";

const preferredLiveStatusUrls = [
  "http://127.0.0.1:8000/api/pulsex/live-status",
  "/api/pulsex/live-status",
];

const configuredLiveStatusUrl = import.meta.env.VITE_PULSEX_LIVE_STATUS_URL as string | undefined;
const LIVE_STATUS_URLS = configuredLiveStatusUrl ? [configuredLiveStatusUrl, ...preferredLiveStatusUrls] : preferredLiveStatusUrls;

const LIVE_SOURCES: ReadonlySet<string> = new Set(["kite_polling", "mock", "unknown"]);

function normalizeLiveStatusData(raw: unknown): LiveStatusData | null {
  if (!raw || typeof raw !== "object") return null;
  const d = raw as Record<string, unknown>;
  if (typeof d.running !== "boolean") return null;
  if (typeof d.live_ticks_seen !== "number" || !Number.isFinite(d.live_ticks_seen)) return null;
  if (typeof d.live_sealed_candles_seen !== "number" || !Number.isFinite(d.live_sealed_candles_seen)) return null;
  if (d.last_tick_time !== null && typeof d.last_tick_time !== "string") return null;
  if (d.last_candle_time !== null && typeof d.last_candle_time !== "string") return null;
  if (d.live_tick_age_seconds !== null && (typeof d.live_tick_age_seconds !== "number" || !Number.isFinite(d.live_tick_age_seconds))) {
    return null;
  }
  if (typeof d.stale_data !== "boolean") return null;
  if (typeof d.stale_threshold_seconds !== "number" || !Number.isFinite(d.stale_threshold_seconds)) return null;
  if (d.live_last_error !== null && typeof d.live_last_error !== "string") return null;
  if (typeof d.source !== "string" || !LIVE_SOURCES.has(d.source)) return null;
  return {
    running: d.running,
    live_ticks_seen: d.live_ticks_seen,
    live_sealed_candles_seen: d.live_sealed_candles_seen,
    last_tick_time: d.last_tick_time,
    last_candle_time: d.last_candle_time,
    live_tick_age_seconds: d.live_tick_age_seconds,
    stale_data: d.stale_data,
    stale_threshold_seconds: d.stale_threshold_seconds,
    live_last_error: d.live_last_error,
    source: d.source as LiveStatusSource,
  };
}

async function fetchFrom(url: string): Promise<LiveStatusEnvelope | null> {
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) return null;
  const body = (await response.json()) as unknown;
  if (!body || typeof body !== "object") return null;
  const e = body as Partial<LiveStatusEnvelope>;
  if (typeof e.available !== "boolean" || typeof e.message !== "string") return null;
  if (!e.available) {
    return {
      available: false,
      message: e.message,
      data: null,
    };
  }
  const normalized = normalizeLiveStatusData(e.data as unknown);
  if (!normalized) return null;
  return {
    available: true,
    message: e.message,
    data: normalized,
  };
}

export async function fetchLiveStatus(): Promise<LiveStatusFetchResult> {
  const attempts: string[] = [];
  for (const url of LIVE_STATUS_URLS) {
    try {
      const status = await fetchFrom(url);
      if (status) return { status, sourceUrl: url };
      attempts.push(`${url} (no usable live-status payload)`);
    } catch (error) {
      attempts.push(`${url} (${error instanceof Error ? error.message : "unknown fetch error"})`);
    }
  }
  throw new Error(`Attempted live-status endpoints: ${attempts.join(" | ")}`);
}

export function getLiveStatusApiUrls(): string[] {
  return [...LIVE_STATUS_URLS];
}
