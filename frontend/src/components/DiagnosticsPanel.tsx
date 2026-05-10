import React from "react";
import type { SnapshotPayload } from "../types";

function JsonBox({ title, data }: { title: string; data: unknown }): JSX.Element {
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ fontWeight: 700, marginBottom: 4 }}>{title}</div>
      <pre
        style={{
          margin: 0,
          padding: 8,
          background: "#f9fafb",
          border: "1px solid #e5e7eb",
          borderRadius: 6,
          fontSize: 12,
          overflowX: "auto",
        }}
      >
        {JSON.stringify(data ?? {}, null, 2)}
      </pre>
    </div>
  );
}

export function DiagnosticsPanel({ snapshot }: { snapshot: SnapshotPayload }): JSX.Element {
  const setupDiag = snapshot.setup?.diagnostics ?? {};
  const decisionDiag = snapshot.decision?.diagnostics ?? {};
  return (
    <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 14 }}>
      <h3 style={{ marginTop: 0 }}>Diagnostics</h3>
      <div><b>Conflict Filter:</b> {String(decisionDiag.conflict_filter_enabled ?? false)}</div>
      <div><b>Stability Layer:</b> {String(decisionDiag.stability_layer_enabled ?? false)}</div>
      <div><b>Block Reason:</b> {String(decisionDiag.block_reason ?? "none")}</div>
      <JsonBox title="structure_state" data={setupDiag.structure_state} />
      <JsonBox title="level_context" data={setupDiag.level_context} />
      <JsonBox title="trend_context" data={setupDiag.trend_context} />
      <JsonBox title="volatility_context" data={setupDiag.volatility_context} />
    </section>
  );
}
