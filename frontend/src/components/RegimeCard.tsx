import React from "react";
import type { SnapshotPayload } from "../types";

function regimeColor(regime: string, direction: string): string {
  if (regime === "OPENING_NOISE") return "#6b7280";
  if (regime === "CHOP" || regime === "RANGE") return "#b45309";
  if (regime === "TREND_CONFIRMED" || regime === "TREND_EMERGING") {
    return direction === "BEARISH" ? "#b91c1c" : "#15803d";
  }
  return "#1f2937";
}

export function RegimeCard({ snapshot }: { snapshot: SnapshotPayload }): JSX.Element {
  return (
    <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 14 }}>
      <h3 style={{ marginTop: 0 }}>Regime</h3>
      <div><b>Regime:</b> <span style={{ color: regimeColor(snapshot.regime, snapshot.direction) }}>{snapshot.regime}</span></div>
      <div><b>Direction:</b> {snapshot.direction}</div>
      <div><b>Confidence:</b> {snapshot.confidence}</div>
      <div><b>Reason:</b> {snapshot.reason}</div>
    </section>
  );
}
