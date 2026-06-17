"use client";

import { useEffect, useRef, useState } from "react";
import {
  createChart,
  ColorType,
  CrosshairMode,
  CandlestickSeries,
  HistogramSeries,
  LineStyle,
  type IChartApi,
  type ISeriesApi,
} from "lightweight-charts";
import type { Bar, VolumeProfile } from "../services/api";

// Width in px reserved for the volume histogram overlay
const HIST_WIDTH = 130;

// Timeframe durations in seconds
const TF_SECONDS: Record<string, number> = {
  "1m": 60,
  "5m": 300,
  "15m": 900,
  "1h": 3600,
  "1d": 86400,
};

function useCountdown(timeframe: string): string {
  const [label, setLabel] = useState("");

  useEffect(() => {
    const secs = TF_SECONDS[timeframe];
    if (!secs) return;

    function tick() {
      const now = Math.floor(Date.now() / 1000);
      const remaining = secs - (now % secs);
      if (secs >= 3600) {
        const h = Math.floor(remaining / 3600);
        const m = Math.floor((remaining % 3600) / 60);
        const s = remaining % 60;
        setLabel(`${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`);
      } else {
        const m = Math.floor(remaining / 60);
        const s = remaining % 60;
        setLabel(`${m}:${String(s).padStart(2, "0")}`);
      }
    }

    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [timeframe]);

  return label;
}

interface Props {
  bars: Bar[];
  liveBar?: Bar | null;
  timeframe?: string;
  weeklyProfile?: VolumeProfile | null;
  asiaProfile?: VolumeProfile | null;
  height?: number;
}

/** Map a price to a canvas y-coordinate using the series price scale. */
function priceToY(
  series: ISeriesApi<"Candlestick">,
  price: number,
): number | null {
  return series.priceToCoordinate(price);
}

/** Draw one volume profile as a horizontal histogram on a canvas. */
function drawProfileHistogram(
  ctx: CanvasRenderingContext2D,
  series: ISeriesApi<"Candlestick">,
  profile: VolumeProfile,
  canvasWidth: number,
) {
  const maxVol = Math.max(...profile.rows.map((r) => r.total_volume));
  if (maxVol === 0) return;

  for (const row of profile.rows) {
    const y1 = priceToY(series, row.price_high);
    const y2 = priceToY(series, row.price_low);
    if (y1 === null || y2 === null) continue;

    const top = Math.min(y1, y2);
    const barH = Math.max(1, Math.abs(y2 - y1));
    const totalW = (row.total_volume / maxVol) * canvasWidth;
    const downW = (row.down_volume / maxVol) * canvasWidth;
    const upW = (row.up_volume / maxVol) * canvasWidth;

    const x = canvasWidth - totalW; // right-aligned

    // Down volume (red)
    ctx.fillStyle = "rgba(239,68,68,0.45)";
    ctx.fillRect(x, top, downW, barH);

    // Up volume (green)
    ctx.fillStyle = "rgba(34,197,94,0.45)";
    ctx.fillRect(x + downW, top, upW, barH);
  }
}

/** Refresh the histogram canvas based on current visible price range. */
function refreshHistogram(
  canvas: HTMLCanvasElement,
  chart: IChartApi,
  series: ISeriesApi<"Candlestick">,
  weeklyProfile: VolumeProfile | null | undefined,
  asiaProfile: VolumeProfile | null | undefined,
) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  // Size canvas to match container height (canvas width is fixed = HIST_WIDTH)
  const containerH = canvas.parentElement?.clientHeight ?? canvas.height;
  canvas.height = containerH;

  ctx.clearRect(0, 0, HIST_WIDTH, containerH);

  if (weeklyProfile) {
    drawProfileHistogram(ctx, series, weeklyProfile, HIST_WIDTH);
  }
  if (asiaProfile) {
    // Overlay Asia profile slightly translucent on top
    ctx.globalAlpha = 0.7;
    drawProfileHistogram(ctx, series, asiaProfile, HIST_WIDTH);
    ctx.globalAlpha = 1.0;
  }
}

export function CandlestickChart({
  bars,
  liveBar,
  timeframe = "1m",
  weeklyProfile,
  asiaProfile,
  height = 420,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const candleSeriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  // Track whether we have already done the initial fitContent so we don't
  // reset the user's scroll/zoom position on every bar refresh.
  const initializedRef = useRef(false);
  // Keep a ref to the latest bars so the build effect can seed the chart
  // without declaring bars as a dependency (which would cause full rebuilds).
  const barsRef = useRef(bars);
  barsRef.current = bars;
  const countdown = useCountdown(timeframe);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: "#111113" },
        textColor: "#9ca3af",
      },
      grid: {
        vertLines: { color: "#1f2937" },
        horzLines: { color: "#1f2937" },
      },
      crosshair: { mode: CrosshairMode.Normal },
      width: el.clientWidth,
      height,
      timeScale: { timeVisible: true, secondsVisible: false },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#22c55e",
      downColor: "#ef4444",
      borderVisible: false,
      wickUpColor: "#22c55e",
      wickDownColor: "#ef4444",
    });
    candleSeriesRef.current = candleSeries;

    const initialBars = barsRef.current;
    if (initialBars.length > 0) {
      const toTime = (t: string) =>
        Math.floor(new Date(t).getTime() / 1000) as unknown as import("lightweight-charts").Time;

      candleSeries.setData(
        initialBars.map((b) => ({
          time: toTime(b.time),
          open: b.open,
          high: b.high,
          low: b.low,
          close: b.close,
        })),
      );

      const volSeries = chart.addSeries(HistogramSeries, {
        priceFormat: { type: "volume" },
        priceScaleId: "vol",
      });
      chart.priceScale("vol").applyOptions({
        scaleMargins: { top: 0.82, bottom: 0 },
      });
      volSeries.setData(
        initialBars.map((b) => ({
          time: toTime(b.time),
          value: b.value,
          color: b.close >= b.open ? "#16a34a55" : "#dc262655",
        })),
      );

      chart.timeScale().fitContent();
      initializedRef.current = true;
    }

    // ------------------------------------------------------------------
    // Volume Profile price lines (POC / VAH / VAL)
    // ------------------------------------------------------------------
    if (weeklyProfile) {
      candleSeries.createPriceLine({
        price: weeklyProfile.poc,
        color: "#f59e0b",
        lineWidth: 2,
        lineStyle: LineStyle.Solid,
        axisLabelVisible: true,
        title: "W-POC",
      });
      candleSeries.createPriceLine({
        price: weeklyProfile.vah,
        color: "#22c55e",
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: "W-VAH",
      });
      candleSeries.createPriceLine({
        price: weeklyProfile.val,
        color: "#ef4444",
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: "W-VAL",
      });
    }

    if (asiaProfile) {
      candleSeries.createPriceLine({
        price: asiaProfile.poc,
        color: "#a78bfa",
        lineWidth: 2,
        lineStyle: LineStyle.Solid,
        axisLabelVisible: true,
        title: "A-POC",
      });
      candleSeries.createPriceLine({
        price: asiaProfile.vah,
        color: "#6ee7b7",
        lineWidth: 1,
        lineStyle: LineStyle.Dotted,
        axisLabelVisible: true,
        title: "A-VAH",
      });
      candleSeries.createPriceLine({
        price: asiaProfile.val,
        color: "#fca5a5",
        lineWidth: 1,
        lineStyle: LineStyle.Dotted,
        axisLabelVisible: true,
        title: "A-VAL",
      });
    }

    // ------------------------------------------------------------------
    // Volume histogram canvas overlay
    // ------------------------------------------------------------------
    let canvas: HTMLCanvasElement | null = null;
    if (weeklyProfile || asiaProfile) {
      canvas = document.createElement("canvas");
      canvas.style.cssText = `
        position:absolute;
        top:0;
        right:0;
        width:${HIST_WIDTH}px;
        pointer-events:none;
      `;
      canvas.width = HIST_WIDTH;
      canvas.height = height;
      el.style.position = "relative";
      el.appendChild(canvas);

      const redraw = () =>
        refreshHistogram(canvas!, chart, candleSeries, weeklyProfile, asiaProfile);

      redraw();
      chart.timeScale().subscribeVisibleLogicalRangeChange(redraw);
      chart.subscribeCrosshairMove(redraw);
    }

    // ------------------------------------------------------------------
    // Resize
    // ------------------------------------------------------------------
    const handleResize = () => {
      if (el) {
        chart.applyOptions({ width: el.clientWidth });
        if (canvas) {
          refreshHistogram(canvas, chart, candleSeries, weeklyProfile, asiaProfile);
        }
      }
    };
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      if (canvas && el.contains(canvas)) el.removeChild(canvas);
      candleSeriesRef.current = null;
      initializedRef.current = false;
      chart.remove();
    };
  // Rebuild only when contract/timeframe changes (profiles and height too).
  // Bar data updates are handled by the separate effect below.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [weeklyProfile, asiaProfile, height]);

  // Update series data without rebuilding the chart (preserves scroll/zoom)
  useEffect(() => {
    const series = candleSeriesRef.current;
    if (!series || bars.length === 0) return;

    const toTime = (t: string) =>
      Math.floor(new Date(t).getTime() / 1000) as unknown as import("lightweight-charts").Time;

    series.setData(
      bars.map((b) => ({
        time: toTime(b.time),
        open: b.open,
        high: b.high,
        low: b.low,
        close: b.close,
      })),
    );

    // First-time seed after chart is built (bars may have arrived after build effect)
    if (!initializedRef.current) {
      initializedRef.current = true;
    }
  }, [bars]);

  // ------------------------------------------------------------------
  // Live bar updates – call series.update() without rebuilding the chart
  // ------------------------------------------------------------------
  useEffect(() => {
    if (!liveBar || !candleSeriesRef.current) return;
    const toTime = (t: string) =>
      Math.floor(new Date(t).getTime() / 1000) as unknown as import("lightweight-charts").Time;
    try {
      candleSeriesRef.current.update({
        time: toTime(liveBar.time),
        open: liveBar.open,
        high: liveBar.high,
        low: liveBar.low,
        close: liveBar.close,
      });
    } catch {
      // Ignore if chart was disposed
    }
  }, [liveBar]);

  return (
    <div style={{ height, position: "relative" }} className="w-full rounded overflow-hidden">
      <div ref={containerRef} style={{ height }} className="w-full" />
      {countdown && (
        <div
          style={{ position: "absolute", bottom: 36, left: 12, pointerEvents: "none" }}
          className="bg-zinc-900/80 border border-zinc-700 rounded px-2 py-0.5 text-xs font-mono text-zinc-300 tabular-nums"
        >
          {countdown}
        </div>
      )}
    </div>
  );
}
