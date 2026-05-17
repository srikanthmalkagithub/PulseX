import React from "react";
import type { LiveStatusEnvelope } from "../types";

type LiveBadge = "LIVE OK" | "STALE" | "STOPPED" | "ERROR" | "UNAVAILABLE";

function classifyLiveBadge(status: LiveStatusEnvelope | null, fetchError: string): LiveBadge {
  if (fetchError) return "ERROR";
  if (!status || !status.available || !status.data) return "UNAVAILABLE";
  if (status.data.live_last_error) return "ERROR";
  if (!status.data.running) return "STOPPED";
  if (status.data.stale_data) return "STALE";
  return "LIVE OK";
}

function badgeStyle(state: LiveBadge): { bg: string; fg: string; border: string } {
  switch (state) {
    case "LIVE OK":
      return { bg: "#dcfce7", fg: "#166534", border: "#86efac" };
    case "STALE":
      return { bg: "#fef3c7", fg: "#92400e", border: "#fcd34d" };
    case "STOPPED":
      return { bg: "#e5e7eb", fg: "#374151", border: "#d1d5db" };
    case "ERROR":
      return { bg: "#fee2e2", fg: "#991b1b", border: "#fca5a5" };
    default:
      return { bg: "#e0f2fe", fg: "#0c4a6e", border: "#7dd3fc" };
  }
}

function displayTs(raw: string | null): string {
  if (!raw) return "-";
  const dt = new Date(raw);
  if (Number.isNaN(dt.getTime())) return raw;
  return dt.toLocaleString();
}

function displayAge(age: number | null): string {
  if (age == null || !Number.isFinite(age)) return "-";
  return `${age.toFixed(1)}s`;
}

export function LiveStatusCard({ status, fetchError, endpoint }: { status: LiveStatusEnvelope | null; fetchError: string; endpoint: string }): JSX.Element {
  const badge = classifyLiveBadge(status, fetchError);
  const tone = badgeStyle(badge);
  const data = status?.data ?? null;
  const errorText = fetchError || data?.live_last_error || (status && !status.available ? status.message : "");
  return (
    <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 12, background: "#fff", marginBottom: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <h3 style={{ margin: 0 }}>Live Runner Status</h3>
        <span
          style={{
            fontSize: 12,
            fontWeight: 700,
            padding: "3px 8px",
            borderRadius: 999,
            background: tone.bg,
            color: tone.fg,
            border: `1px solid ${tone.border}`,
          }}
        >
          {badge}
        </span>
      </div>
      <div style={{ fontSize: 12, color: "#4b5563", marginBottom: 8 }}>Endpoint: {endpoint || "/api/pulsex/live-status"}</div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 8, fontSize: 13 }}>
        <div>Source: {data?.source ?? "-"}</div>
        <div>Last Tick Age: {displayAge(data?.live_tick_age_seconds ?? null)}</div>
        <div>Ticks Seen: {data?.live_ticks_seen ?? "-"}</div>
        <div>Sealed Candles: {data?.live_sealed_candles_seen ?? "-"}</div>
        <div>Last Tick Time: {displayTs(data?.last_tick_time ?? null)}</div>
        <div>Last Candle Time: {displayTs(data?.last_candle_time ?? null)}</div>
      </div>
      {errorText ? <div style={{ marginTop: 8, fontSize: 12, color: "#991b1b" }}>Error: {errorText}</div> : null}
    </section>
  );
}
