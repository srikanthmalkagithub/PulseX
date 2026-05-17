import React, { useEffect, useMemo, useState } from "react";
import { fetchLatestSnapshot, getApiUrls } from "./api";
import { fetchLatestChart, getChartApiUrls } from "./chartApi";
import { fetchLiveStatus, getLiveStatusApiUrls } from "./liveStatusApi";
import type { ChartCandle, ChartMarker, ChartOverlay, ChartPayload, ChartStructureBlock, LiveStatusEnvelope, SnapshotPayload } from "./types";
import { StatusCard } from "./components/StatusCard";
import { RegimeCard } from "./components/RegimeCard";
import { SetupCard } from "./components/SetupCard";
import { DecisionCard } from "./components/DecisionCard";
import { DiagnosticsPanel } from "./components/DiagnosticsPanel";
import { MOCK_SCENARIO_LABELS, MOCK_SNAPSHOTS, type MockScenarioKey } from "./mockSnapshots";
import { MOCK_CANDLES } from "./mockCandles";
import { ChartView } from "./components/ChartView";
import { LiveStatusCard } from "./components/LiveStatusCard";

const POLL_INTERVAL_MS = 2000;
const STALE_MS = 10000;
type DataMode = "LIVE" | "MOCK";

function decisionTone(decision: string | undefined): "neutral" | "good" | "warn" | "danger" | "muted" {
  switch (decision) {
    case "BUY":
      return "good";
    case "SELL":
      return "danger";
    case "WATCH_BUY":
      return "good";
    case "WATCH_SELL":
      return "warn";
    case "NO_TRADE":
      return "muted";
    default:
      return "neutral";
  }
}

export default function App(): JSX.Element {
  const [snapshot, setSnapshot] = useState<SnapshotPayload>(MOCK_SNAPSHOTS.NO_TRADE_OPENING_NOISE);
  const [error, setError] = useState<string>("");
  const [lastOkAt, setLastOkAt] = useState<number>(0);
  const [mode, setMode] = useState<DataMode>("MOCK");
  const [scenario, setScenario] = useState<MockScenarioKey>("NO_TRADE_OPENING_NOISE");
  const [liveEndpoint, setLiveEndpoint] = useState<string>("");
  const [liveRetryNonce, setLiveRetryNonce] = useState<number>(0);
  const [liveChart, setLiveChart] = useState<ChartPayload | null>(null);
  const [chartEndpoint, setChartEndpoint] = useState<string>("");
  const [liveStatus, setLiveStatus] = useState<LiveStatusEnvelope | null>(null);
  const [liveStatusError, setLiveStatusError] = useState<string>("");
  const [liveStatusEndpoint, setLiveStatusEndpoint] = useState<string>("");

  useEffect(() => {
    if (mode === "MOCK") {
      setSnapshot(MOCK_SNAPSHOTS[scenario]);
      setError("");
      setLiveChart(null);
      setChartEndpoint("");
      setLiveStatus(null);
      setLiveStatusError("");
      setLiveStatusEndpoint("");
      return;
    }
    let mounted = true;
    const pull = async () => {
      try {
        const result = await fetchLatestSnapshot();
        if (!mounted) return;
        setSnapshot(result.snapshot);
        setLiveEndpoint(result.sourceUrl);
        setError("");
        setLastOkAt(Date.now());
      } catch (err) {
        if (!mounted) return;
        setError(`Live snapshot unavailable: ${err instanceof Error ? err.message : "Fetch failed"}`);
      }
      try {
        const chartResult = await fetchLatestChart();
        if (!mounted) return;
        setLiveChart(chartResult.chart);
        setChartEndpoint(chartResult.sourceUrl);
      } catch {
        /* chart is optional; mock fallback in ChartView */
      }
      try {
        const liveStatusResult = await fetchLiveStatus();
        if (!mounted) return;
        setLiveStatus(liveStatusResult.status);
        setLiveStatusEndpoint(liveStatusResult.sourceUrl);
        setLiveStatusError("");
      } catch (err) {
        if (!mounted) return;
        setLiveStatusError(`Live status unavailable: ${err instanceof Error ? err.message : "Fetch failed"}`);
      }
    };
    pull();
    const timer = setInterval(pull, POLL_INTERVAL_MS);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [mode, scenario, liveRetryNonce]);

  const isStale = useMemo(() => lastOkAt > 0 && Date.now() - lastOkAt > STALE_MS, [lastOkAt]);
  const confidence = snapshot?.decision?.confidence ?? snapshot?.confidence ?? 0;

  const chartCandles: ChartCandle[] = useMemo(() => {
    if (mode === "LIVE" && liveChart?.candles?.length) {
      return liveChart.candles;
    }
    return MOCK_CANDLES;
  }, [mode, liveChart]);

  const chartOverlays: ChartOverlay[] = useMemo(() => {
    if (mode === "LIVE" && liveChart?.candles?.length && liveChart.overlays?.length) {
      return liveChart.overlays;
    }
    return [];
  }, [mode, liveChart]);

  const chartMarkers: ChartMarker[] = useMemo(() => {
    if (mode === "LIVE" && liveChart?.candles?.length && Array.isArray(liveChart.markers)) {
      return liveChart.markers;
    }
    return [];
  }, [mode, liveChart]);

  const chartStructure: ChartStructureBlock | null = useMemo(() => {
    if (mode === "LIVE" && liveChart?.candles?.length && liveChart.structure) {
      return liveChart.structure;
    }
    return null;
  }, [mode, liveChart]);

  const chartSourceHint = useMemo(() => {
    if (mode === "MOCK") {
      return "Mock candles (MOCK mode)";
    }
    if (liveChart?.candles?.length) {
      return `Backend chart (${chartEndpoint || "chart API"}) · ${liveChart.instrument} ${liveChart.timeframe}`;
    }
    return "Mock candles (chart API unavailable or empty — snapshot may still be live)";
  }, [mode, liveChart, chartEndpoint]);
  const statusText =
    mode === "MOCK"
      ? `Mode: MOCK | Scenario: ${MOCK_SCENARIO_LABELS[scenario]}`
      : error
        ? `Mode: LIVE | ${error}`
        : `Mode: LIVE | Endpoint: ${liveEndpoint || getApiUrls()[0]}`;

  return (
    <div style={{ fontFamily: "Inter, Segoe UI, Arial, sans-serif", padding: 16, background: "#f3f4f6", minHeight: "100vh" }}>
      <h1 style={{ marginTop: 0 }}>PulseX Dashboard</h1>
      <div style={{ marginBottom: 12, fontSize: 13, color: "#6b7280" }}>
        Polling every 2s. Snapshot URLs: {getApiUrls().join(" -> ")}
        {mode === "LIVE" ? (
          <>
            <br />
            Chart URLs: {getChartApiUrls().join(" -> ")}
          <br />
          Live Status URLs: {getLiveStatusApiUrls().join(" -> ")}
          </>
        ) : null}
      </div>
      <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 10 }}>
        <button
          type="button"
          onClick={() => setMode("MOCK")}
          style={{ padding: "6px 10px", borderRadius: 6, border: mode === "MOCK" ? "2px solid #2563eb" : "1px solid #d1d5db" }}
        >
          Mock
        </button>
        <button
          type="button"
          onClick={() => setMode("LIVE")}
          style={{ padding: "6px 10px", borderRadius: 6, border: mode === "LIVE" ? "2px solid #2563eb" : "1px solid #d1d5db" }}
        >
          Live
        </button>
        <label style={{ fontSize: 13 }}>
          Scenario:{" "}
          <select
            value={scenario}
            onChange={(event) => setScenario(event.target.value as MockScenarioKey)}
            disabled={mode === "LIVE"}
            style={{ marginLeft: 4 }}
          >
            {Object.entries(MOCK_SCENARIO_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div style={{ marginBottom: 10, fontSize: 13, color: "#374151" }}>{statusText}</div>
      {mode === "LIVE" && error && <div style={{ marginBottom: 10, color: "#991b1b" }}>Fetch error: {error}</div>}
      {mode === "LIVE" ? <LiveStatusCard status={liveStatus} fetchError={liveStatusError} endpoint={liveStatusEndpoint} /> : null}
      {mode === "LIVE" && (
        <button
          type="button"
          onClick={() => setLiveRetryNonce((value) => value + 1)}
          style={{ marginBottom: 10, padding: "6px 10px", borderRadius: 6, border: "1px solid #d1d5db", background: "#fff" }}
        >
          Retry Live Snapshot
        </button>
      )}
      {mode === "LIVE" && isStale && <div style={{ marginBottom: 10, color: "#b45309" }}>Snapshot is stale.</div>}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 10, marginBottom: 14 }}>
        <StatusCard title="Regime" value={snapshot?.regime ?? "-"} tone={snapshot?.regime === "OPENING_NOISE" ? "muted" : "neutral"} />
        <StatusCard title="Setup" value={snapshot?.setup?.setup_type ?? "-"} />
        <StatusCard title="Decision" value={snapshot?.decision?.decision ?? "-"} tone={decisionTone(snapshot?.decision?.decision)} />
        <StatusCard title="Confidence" value={String(confidence)} />
      </div>

      <ChartView
        candles={chartCandles}
        overlays={chartOverlays}
        markers={chartMarkers}
        structure={chartStructure}
        chartSourceHint={chartSourceHint}
      />

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
        <RegimeCard snapshot={snapshot} />
        <SetupCard snapshot={snapshot} />
        <DecisionCard snapshot={snapshot} />
        <DiagnosticsPanel snapshot={snapshot} />
      </div>
    </div>
  );
}
