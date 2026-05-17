import React, { useEffect, useMemo, useRef, useState } from "react";
import { CandlestickSeries, ColorType, LineSeries, createChart, createSeriesMarkers } from "lightweight-charts";
import type { UTCTimestamp } from "lightweight-charts";
import type { SeriesMarker } from "lightweight-charts";
import { isoToUtcTimestamp } from "../chartTime";
import type {
  ChartCandle,
  ChartMarker,
  ChartMarkerShape,
  ChartOverlay,
  ChartStructureBlock,
  ChartStructureLiquidityEvent,
  ChartStructureLabel,
  ChartStructureObservation,
  ChartStructureTransition,
  ChartStructureZone,
} from "../types";

export interface ChartViewProps {
  candles: ChartCandle[];
  overlays: ChartOverlay[];
  /** Server-provided markers only (M7); empty when mock fallback or NO_TRADE. */
  markers: ChartMarker[];
  /** M10: normalized backend swing labels; omit or null when absent (MOCK / old schema). */
  structure?: ChartStructureBlock | null;
  /** Optional hint: backend vs mock fallback */
  chartSourceHint?: string;
}

function lineStyleForSeries(seriesId: string): { color: string; lineWidth: 2 } {
  switch (seriesId) {
    case "vwap":
      return { color: "#7c3aed", lineWidth: 2 };
    case "ema_20":
      return { color: "#2563eb", lineWidth: 2 };
    case "ema_50":
      return { color: "#64748b", lineWidth: 2 };
    default:
      return { color: "#94a3b8", lineWidth: 2 };
  }
}

function markerColor(decisionType: string): string {
  switch (decisionType) {
    case "BUY":
      return "#16a34a";
    case "SELL":
      return "#dc2626";
    case "WATCH_BUY":
      return "#2563eb";
    case "WATCH_SELL":
      return "#ea580c";
    default:
      return "#6b7280";
  }
}

function isMarkerShape(s: string): s is ChartMarkerShape {
  return s === "arrowUp" || s === "arrowDown" || s === "circle";
}

function structureLabelColor(label: ChartStructureLabel): string {
  switch (label) {
    case "HH":
      return "#15803d";
    case "LH":
      return "#c2410c";
    case "HL":
      return "#1d4ed8";
    case "LL":
      return "#b91c1c";
    default:
      return "#64748b";
  }
}

function tierMarkerSize(tier: string | undefined): number {
  if (tier === "HIGH") return 1.05;
  if (tier === "MEDIUM") return 0.88;
  if (tier === "LOW") return 0.72;
  return 0.9;
}

function hexWithAlpha(hex: string, alpha: number): string {
  const m = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex.trim());
  if (!m) return hex;
  const r = parseInt(m[1], 16);
  const g = parseInt(m[2], 16);
  const b = parseInt(m[3], 16);
  return `rgba(${r},${g},${b},${alpha})`;
}

/** M10: square markers, bar-relative position from backend label only (no client math). */
function toStructureMarkers(observations: ChartStructureObservation[]): SeriesMarker<UTCTimestamp>[] {
  const out: SeriesMarker<UTCTimestamp>[] = [];
  for (const o of observations) {
    if (o.label === null) continue;
    const t = isoToUtcTimestamp(o.time);
    if (t === null) continue;
    const position = o.label === "HH" || o.label === "LH" ? "aboveBar" : "belowBar";
    const tier = o.confidence_tier;
    const base = structureLabelColor(o.label);
    const color = tier === "LOW" ? hexWithAlpha(base, 0.45) : tier === "MEDIUM" ? hexWithAlpha(base, 0.72) : base;
    out.push({
      time: t,
      position,
      shape: "square",
      color,
      text: o.label,
      size: tierMarkerSize(tier),
    });
  }
  return out;
}

function transitionMarkerLabel(t: ChartStructureTransition): string {
  const arrow = t.direction === "bullish" ? "↑" : "↓";
  const kind = t.type === "BOS" ? "BOS" : "CHoCH";
  return `${kind}${arrow}`;
}

function transitionMarkerStyle(
  t: ChartStructureTransition
): { position: "aboveBar" | "belowBar"; color: string } {
  const tier = t.confidence_tier;
  const alpha = tier === "LOW" ? 0.42 : tier === "MEDIUM" ? 0.68 : 1;
  if (t.type === "BOS") {
    if (t.direction === "bullish") return { position: "belowBar", color: hexWithAlpha("#047857", alpha) };
    return { position: "aboveBar", color: hexWithAlpha("#b91c1c", alpha) };
  }
  if (t.direction === "bullish") return { position: "belowBar", color: hexWithAlpha("#7c3aed", alpha) };
  return { position: "aboveBar", color: hexWithAlpha("#d97706", alpha) };
}

/** M12: circle markers; bar position from backend type+direction only. */
function toTransitionMarkers(transitions: ChartStructureTransition[]): SeriesMarker<UTCTimestamp>[] {
  const out: SeriesMarker<UTCTimestamp>[] = [];
  for (const tr of transitions) {
    const ts = isoToUtcTimestamp(tr.time);
    if (ts === null) continue;
    const { position, color } = transitionMarkerStyle(tr);
    out.push({
      time: ts,
      position,
      shape: "circle",
      color,
      text: transitionMarkerLabel(tr),
      size: tierMarkerSize(tr.confidence_tier),
    });
  }
  return out;
}

/** M16: dedicated sweep markers from backend liquidity events only (no client sweep math). */
function toLiquiditySweepMarkers(events: ChartStructureLiquidityEvent[]): SeriesMarker<UTCTimestamp>[] {
  const out: SeriesMarker<UTCTimestamp>[] = [];
  for (const evt of events) {
    if (evt.type !== "liquidity_sweep") continue;
    const ts = isoToUtcTimestamp(evt.time);
    if (ts === null) continue;
    const bullish = evt.direction === "bullish";
    const tier = evt.confidence_tier;
    const base = bullish ? "#0ea5e9" : "#f97316";
    const color = tier === "LOW" ? hexWithAlpha(base, 0.4) : tier === "MEDIUM" ? hexWithAlpha(base, 0.72) : base;
    out.push({
      time: ts,
      position: bullish ? "belowBar" : "aboveBar",
      shape: bullish ? "arrowUp" : "arrowDown",
      color,
      text: bullish ? "Sweep↑" : "Sweep↓",
      size: tier === "HIGH" ? 1.15 : tier === "MEDIUM" ? 1.0 : 0.82,
    });
  }
  return out;
}

function mergeMarkersForDisplay(
  swingMarkers: SeriesMarker<UTCTimestamp>[],
  transitionMarkers: SeriesMarker<UTCTimestamp>[],
  liquiditySweepMarkers: SeriesMarker<UTCTimestamp>[],
  decisionMarkers: SeriesMarker<UTCTimestamp>[]
): SeriesMarker<UTCTimestamp>[] {
  return [...swingMarkers, ...transitionMarkers, ...liquiditySweepMarkers, ...decisionMarkers].sort(
    (a, b) => (a.time as number) - (b.time as number)
  );
}

function markerColorForDecision(decisionType: string, tier?: string): string {
  const base = markerColor(decisionType);
  if (tier === "LOW") return hexWithAlpha(base, 0.42);
  if (tier === "MEDIUM") return hexWithAlpha(base, 0.75);
  return base;
}

function toBackendMarkers(markers: ChartMarker[]): SeriesMarker<UTCTimestamp>[] {
  const out: SeriesMarker<UTCTimestamp>[] = [];
  for (const m of markers) {
    const t = isoToUtcTimestamp(m.time);
    if (t === null) continue;
    if (m.position !== "aboveBar" && m.position !== "belowBar") continue;
    if (!isMarkerShape(m.shape)) continue;
    out.push({
      time: t,
      position: m.position,
      color: markerColorForDecision(m.decision_type, m.confidence_tier),
      shape: m.shape,
      text: m.label,
      size: tierMarkerSize(m.confidence_tier),
    });
  }
  return out;
}

function toLineData(overlay: ChartOverlay): { time: UTCTimestamp; value: number }[] {
  if (overlay.kind !== "line") {
    return [];
  }
  const out: { time: UTCTimestamp; value: number }[] = [];
  for (const p of overlay.data) {
    const t = isoToUtcTimestamp(p.time);
    if (t !== null) {
      out.push({ time: t, value: p.value });
    }
  }
  return out;
}

/** Cap series count so the chart stays responsive if the backend sends many zones. */
const MAX_STRUCTURE_ZONES = 24;

type ZoneBandSpec = {
  color: string;
  lineWidth: 2 | 3;
  upper: { time: UTCTimestamp; value: number }[];
  lower: { time: UTCTimestamp; value: number }[];
};

/** M14: styling from backend `type` + `status` + optional M22 `confidence_tier`. */
function zoneLineStyle(z: ChartStructureZone): { color: string; lineWidth: 2 | 3 } {
  const strong = z.status === "active";
  const tier = z.confidence_tier;
  const mult = tier === "LOW" ? 0.35 : tier === "MEDIUM" ? 0.62 : 1;
  if (z.type === "supply") {
    const a = (strong ? 0.78 : 0.28) * mult;
    return strong ? { color: `rgba(220, 38, 38, ${Math.max(a, 0.18)})`, lineWidth: 3 } : { color: `rgba(220, 38, 38, ${Math.max(a, 0.12)})`, lineWidth: 2 };
  }
  const a = (strong ? 0.78 : 0.26) * mult;
  return strong
    ? { color: `rgba(22, 163, 74, ${Math.max(a, 0.18)})`, lineWidth: 3 }
    : { color: `rgba(22, 163, 74, ${Math.max(a, 0.12)})`, lineWidth: 2 };
}

function buildZoneBandSpecs(zones: ChartStructureZone[] | undefined): ZoneBandSpec[] {
  if (!zones?.length) return [];
  const specs: ZoneBandSpec[] = [];
  for (const z of zones) {
    const t0 = isoToUtcTimestamp(z.start_time);
    const t1 = isoToUtcTimestamp(z.end_time);
    if (t0 === null || t1 === null) continue;
    if (t1 < t0) continue;
    const { color, lineWidth } = zoneLineStyle(z);
    specs.push({
      color,
      lineWidth,
      upper: [
        { time: t0, value: z.high },
        { time: t1, value: z.high },
      ],
      lower: [
        { time: t0, value: z.low },
        { time: t1, value: z.low },
      ],
    });
  }
  specs.sort((a, b) => (a.upper[0].time as number) - (b.upper[0].time as number));
  return specs.slice(-MAX_STRUCTURE_ZONES);
}

export function ChartView({ candles, overlays, markers, structure, chartSourceHint }: ChartViewProps): JSX.Element {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [chartError, setChartError] = useState<string>("");

  const chartData = useMemo(
    () =>
      candles.map((c) => {
        const t = isoToUtcTimestamp(c.time);
        return {
          time: t,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        };
      }),
    [candles]
  );

  const validChartData = useMemo(() => chartData.filter((row): row is typeof row & { time: UTCTimestamp } => row.time !== null), [chartData]);

  const seriesMarkers = useMemo(() => {
    const decision = toBackendMarkers(markers);
    const swingRows = structure?.observations?.length ? toStructureMarkers(structure.observations) : [];
    const transitionRows = structure?.transitions?.length ? toTransitionMarkers(structure.transitions) : [];
    const liquidityRows = structure?.liquidity_events?.length ? toLiquiditySweepMarkers(structure.liquidity_events) : [];
    return mergeMarkersForDisplay(swingRows, transitionRows, liquidityRows, decision);
  }, [markers, structure]);

  const zoneBandSpecs = useMemo(() => buildZoneBandSpecs(structure?.zones), [structure?.zones]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    if (validChartData.length === 0) return;

    let chart: ReturnType<typeof createChart> | null = null;
    let resizeObserver: ResizeObserver | null = null;

    try {
      setChartError("");
      chart = createChart(container, {
        height: 320,
        layout: {
          background: { type: ColorType.Solid, color: "#ffffff" },
          textColor: "#111827",
        },
        grid: {
          vertLines: { color: "#f3f4f6" },
          horzLines: { color: "#f3f4f6" },
        },
        rightPriceScale: { visible: true },
        timeScale: { visible: true, timeVisible: true, secondsVisible: false },
      });

      const zoneLineOptions = {
        lastValueVisible: false,
        priceLineVisible: false,
        crosshairMarkerVisible: false,
        pointMarkersVisible: false,
        title: "",
      } as const;

      for (const spec of zoneBandSpecs) {
        const upper = chart.addSeries(LineSeries, {
          color: spec.color,
          lineWidth: spec.lineWidth,
          ...zoneLineOptions,
        });
        upper.setData(spec.upper);
        const lower = chart.addSeries(LineSeries, {
          color: spec.color,
          lineWidth: spec.lineWidth,
          ...zoneLineOptions,
        });
        lower.setData(spec.lower);
      }

      const candleSeries = chart.addSeries(CandlestickSeries, {
        upColor: "#16a34a",
        downColor: "#dc2626",
        borderVisible: false,
        wickUpColor: "#16a34a",
        wickDownColor: "#dc2626",
      });
      candleSeries.setData(validChartData);

      for (const overlay of overlays) {
        if (overlay.kind !== "line") continue;
        const lineData = toLineData(overlay);
        if (lineData.length === 0) continue;
        const style = lineStyleForSeries(overlay.series_id);
        const lineSeries = chart.addSeries(LineSeries, {
          color: style.color,
          lineWidth: style.lineWidth,
          title: overlay.label,
        });
        lineSeries.setData(lineData);
      }

      createSeriesMarkers(candleSeries, seriesMarkers);
      chart.timeScale().fitContent();

      resizeObserver = new ResizeObserver((entries) => {
        for (const entry of entries) {
          chart?.applyOptions({ width: entry.contentRect.width });
        }
      });
      resizeObserver.observe(container);
    } catch (error) {
      setChartError(error instanceof Error ? error.message : "Chart initialization failed");
    }

    return () => {
      resizeObserver?.disconnect();
      chart?.remove();
    };
  }, [validChartData, overlays, seriesMarkers, zoneBandSpecs]);

  return (
    <section style={{ border: "1px solid #d1d5db", borderRadius: 8, padding: 12, background: "#fff", marginBottom: 12 }}>
      <h3 style={{ marginTop: 0 }}>Candle Chart</h3>
      {chartSourceHint ? (
        <div style={{ fontSize: 12, color: "#6b7280", marginBottom: 8 }}>{chartSourceHint}</div>
      ) : null}
      {candles.length === 0 ? (
        <div style={{ minHeight: 320, display: "grid", placeItems: "center", color: "#6b7280" }}>No candle data</div>
      ) : chartError ? (
        <div style={{ minHeight: 320, display: "grid", placeItems: "center", color: "#991b1b" }}>
          Chart unavailable: {chartError}
        </div>
      ) : validChartData.length === 0 ? (
        <div style={{ minHeight: 320, display: "grid", placeItems: "center", color: "#6b7280" }}>No valid candle times</div>
      ) : (
        <>
          <div ref={containerRef} style={{ width: "100%", minHeight: 320 }} />
          <ChartLegend
            hasSwingLabels={Boolean(structure?.observations?.some((o) => o.label != null))}
            hasTransitions={Boolean(structure?.transitions && structure.transitions.length > 0)}
            hasZones={Boolean(structure?.zones && structure.zones.length > 0)}
            hasLiquiditySweeps={Boolean(structure?.liquidity_events && structure.liquidity_events.length > 0)}
          />
        </>
      )}
    </section>
  );
}

function legendItem(color: string, text: string): JSX.Element {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
      <span style={{ width: 10, height: 10, background: color, borderRadius: 2, flexShrink: 0 }} aria-hidden />
      {text}
    </span>
  );
}

function ChartLegend({
  hasSwingLabels,
  hasTransitions,
  hasZones,
  hasLiquiditySweeps,
}: {
  hasSwingLabels: boolean;
  hasTransitions: boolean;
  hasZones: boolean;
  hasLiquiditySweeps: boolean;
}): JSX.Element {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 8,
        fontSize: 12,
        marginTop: 10,
        paddingTop: 10,
        borderTop: "1px solid #e5e7eb",
        color: "#374151",
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", gap: "12px 16px" }}>
        {legendItem("#7c3aed", "VWAP")}
        {legendItem("#2563eb", "EMA 20")}
        {legendItem("#64748b", "EMA 50")}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "12px 16px", alignItems: "center" }}>
        <span style={{ fontWeight: 600, color: "#111827" }}>Zones (backend)</span>
        {legendItem("rgba(220, 38, 38, 0.78)", "Supply (active)")}
        {legendItem("rgba(220, 38, 38, 0.28)", "Supply (broken)")}
        {legendItem("rgba(22, 163, 74, 0.78)", "Demand (active)")}
        {legendItem("rgba(22, 163, 74, 0.26)", "Demand (broken)")}
        {!hasZones ? <span style={{ color: "#9ca3af" }}>— none in payload (flat high/low bands)</span> : null}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "12px 16px", alignItems: "center" }}>
        <span style={{ fontWeight: 600, color: "#111827" }}>Swings (backend)</span>
        {legendItem("#15803d", "HH")}
        {legendItem("#c2410c", "LH")}
        {legendItem("#1d4ed8", "HL")}
        {legendItem("#b91c1c", "LL")}
        {!hasSwingLabels ? <span style={{ color: "#9ca3af" }}>— no labeled swings in payload</span> : null}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "12px 16px", alignItems: "center" }}>
        <span style={{ fontWeight: 600, color: "#111827" }}>Transitions (backend)</span>
        {legendItem("#047857", "BOS↑")}
        {legendItem("#b91c1c", "BOS↓")}
        {legendItem("#7c3aed", "CHoCH↑")}
        {legendItem("#d97706", "CHoCH↓")}
        {!hasTransitions ? <span style={{ color: "#9ca3af" }}>— none in payload</span> : null}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "12px 16px", alignItems: "center" }}>
        <span style={{ fontWeight: 600, color: "#111827" }}>Liquidity Sweeps (backend)</span>
        {legendItem("#0ea5e9", "Bullish Sweep↑")}
        {legendItem("#f97316", "Bearish Sweep↓")}
        {!hasLiquiditySweeps ? <span style={{ color: "#9ca3af" }}>— none in payload</span> : null}
      </div>
    </div>
  );
}
