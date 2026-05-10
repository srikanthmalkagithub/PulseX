import React from "react";
import type { SnapshotPayload } from "../types";

function decisionColor(decision: string): string {
  switch (decision) {
    case "WATCH_BUY":
      return "#0f766e";
    case "WATCH_SELL":
      return "#c2410c";
    case "BUY":
      return "#166534";
    case "SELL":
      return "#991b1b";
    default:
      return "#4b5563";
  }
}

export function DecisionCard({ snapshot }: { snapshot: SnapshotPayload }): JSX.Element {
  const decision = snapshot.decision;
  if (!decision) {
    return <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 14 }}>Decision unavailable.</section>;
  }
  return (
    <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 14 }}>
      <h3 style={{ marginTop: 0 }}>Decision</h3>
      <div><b>Decision:</b> <span style={{ color: decisionColor(decision.decision), fontWeight: 700 }}>{decision.decision}</span></div>
      <div><b>Direction:</b> {decision.direction}</div>
      <div><b>Confidence:</b> {decision.confidence}</div>
      <div><b>Reason:</b> {decision.reason}</div>
    </section>
  );
}
