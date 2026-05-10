import type { UTCTimestamp } from "lightweight-charts";

/**
 * Convert backend ISO-8601 bar time to lightweight-charts UTCTimestamp (UTC seconds).
 * Invalid strings return null so callers can skip points without breaking the series.
 */
export function isoToUtcTimestamp(iso: string): UTCTimestamp | null {
  const ms = Date.parse(iso);
  if (Number.isNaN(ms)) {
    return null;
  }
  return Math.floor(ms / 1000) as UTCTimestamp;
}
