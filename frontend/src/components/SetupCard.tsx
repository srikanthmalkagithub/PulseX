import React from "react";
import type { SnapshotPayload } from "../types";

export function SetupCard({ snapshot }: { snapshot: SnapshotPayload }): JSX.Element {
  const setup = snapshot.setup;
  if (!setup) {
    return <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 14 }}>Setup unavailable.</section>;
  }
  const band = setup.diagnostics?.confidence_band ?? "LOW";
  const summary = setup.diagnostics?.setup_summary ?? "n/a";
  return (
    <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 14 }}>
      <h3 style={{ marginTop: 0 }}>Setup</h3>
      <div><b>Type:</b> {setup.setup_type}</div>
      <div><b>Direction:</b> {setup.setup_direction}</div>
      <div><b>Confidence:</b> {setup.confidence}</div>
      <div><b>Confidence Band:</b> {band}</div>
      <div><b>Summary:</b> {summary}</div>
      <div><b>Reason:</b> {setup.reason}</div>
    </section>
  );
}
