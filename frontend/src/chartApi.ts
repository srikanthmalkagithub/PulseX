import type { ChartFetchResult, ChartPayload, ChartPayloadEnvelope } from "./types";

const chartPreferredUrls = [
  "http://127.0.0.1:8000/api/pulsex/chart",
  "/api/pulsex/chart",
];

const configuredChartUrl = import.meta.env.VITE_PULSEX_CHART_URL as string | undefined;
const CHART_URLS = configuredChartUrl ? [configuredChartUrl, ...chartPreferredUrls] : chartPreferredUrls;

function isChartPayload(value: unknown): value is ChartPayload {
  if (!value || typeof value !== "object") return false;
  const v = value as Record<string, unknown>;
  if (!Array.isArray(v.candles)) return false;
  if (v.overlays !== undefined && !Array.isArray(v.overlays)) return false;
  if (v.markers !== undefined && !Array.isArray(v.markers)) return false;
  return true;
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
