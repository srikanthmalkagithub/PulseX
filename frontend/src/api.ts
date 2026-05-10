import type { SnapshotEnvelope, SnapshotFetchResult, SnapshotPayload } from "./types";

const preferredUrls = [
  "http://127.0.0.1:8000/api/pulsex/latest",
  "http://127.0.0.1:8000/logs/pulsex/latest_snapshot.json",
  "/api/pulsex/latest",
  "/logs/pulsex/latest_snapshot.json",
];

const configuredUrl = import.meta.env.VITE_PULSEX_SNAPSHOT_URL as string | undefined;
const API_URLS = configuredUrl ? [...preferredUrls, configuredUrl] : preferredUrls;

async function fetchFrom(url: string): Promise<SnapshotPayload | null> {
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    return null;
  }
  const payload = (await response.json()) as unknown;
  if (!payload || typeof payload !== "object") {
    return null;
  }
  const maybeEnvelope = payload as Partial<SnapshotEnvelope>;
  if ("available" in maybeEnvelope && "data" in maybeEnvelope) {
    if (!maybeEnvelope.available || !maybeEnvelope.data) {
      return null;
    }
    return maybeEnvelope.data;
  }
  return payload as SnapshotPayload;
}

export async function fetchLatestSnapshot(): Promise<SnapshotFetchResult> {
  const attempts: string[] = [];
  for (const url of API_URLS) {
    try {
      const data = await fetchFrom(url);
      if (data) {
        return { snapshot: data, sourceUrl: url };
      }
      attempts.push(`${url} (no usable snapshot payload)`);
    } catch (error) {
      const reason = error instanceof Error ? error.message : "unknown fetch error";
      attempts.push(`${url} (${reason})`);
    }
  }
  throw new Error(`Attempted endpoints: ${attempts.join(" | ")}`);
}

export function getApiUrls(): string[] {
  return API_URLS;
}
