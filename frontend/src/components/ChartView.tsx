import React, { useEffect, useMemo, useRef, useState } from "react";
import { CandlestickSeries, ColorType, LineSeries, createChart, createSeriesMarkers } from "lightweight-charts";
import type { UTCTimestamp } from "lightweight-charts";
import type { SeriesMarker } from "lightweight-charts";
import { isoToUtcTimestamp } from "../chartTime";
import type { ChartCandle, ChartMarker, ChartMarkerShape, ChartOverlay } from "../types";

export interface ChartViewProps {
  candles: ChartCandle[];
  overlays: ChartOverlay[];
  /** Server-provided markers only (M7); empty when mock fallback or NO_TRADE. */
  markers: ChartMarker[];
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
      color: markerColor(m.decision_type),
      shape: m.shape,
      text: m.label,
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

export function ChartView({ candles, overlays, markers, chartSourceHint }: ChartViewProps): JSX.Element {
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

  const seriesMarkers = useMemo(() => toBackendMarkers(markers), [markers]);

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
  }, [validChartData, overlays, seriesMarkers]);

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
        <div ref={containerRef} style={{ width: "100%", minHeight: 320 }} />
      )}
    </section>
  );
}
