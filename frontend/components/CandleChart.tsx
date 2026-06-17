"use client";

import { useEffect, useRef } from "react";
import {
  createChart,
  ColorType,
  CrosshairMode,
  CandlestickSeries,
  HistogramSeries,
} from "lightweight-charts";
import type { Bar } from "../services/market";
import { LoadingState } from "./LoadingState";

interface Props {
  bars: Bar[];
  loading?: boolean;
  height?: number;
}

export function CandleChart({ bars, loading = false, height = 440 }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || bars.length === 0) return;

    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: "#0f0f11" },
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

    const candles = chart.addSeries(CandlestickSeries, {
      upColor:       "#22c55e",
      downColor:     "#ef4444",
      borderVisible: false,
      wickUpColor:   "#22c55e",
      wickDownColor: "#ef4444",
    });

    candles.setData(
      bars.map((b) => ({
        time:  b.time as unknown as import("lightweight-charts").Time,
        open:  b.open,
        high:  b.high,
        low:   b.low,
        close: b.close,
      })),
    );

    const volume = chart.addSeries(HistogramSeries, {
      priceFormat: { type: "volume" },
      priceScaleId: "vol",
    });
    chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
    volume.setData(
      bars.map((b) => ({
        time:  b.time as unknown as import("lightweight-charts").Time,
        value: b.value,
        color: b.close >= b.open ? "#16a34a55" : "#dc262655",
      })),
    );

    chart.timeScale().fitContent();

    const onResize = () => chart.applyOptions({ width: el.clientWidth });
    window.addEventListener("resize", onResize);

    return () => {
      window.removeEventListener("resize", onResize);
      chart.remove();
    };
  }, [bars, height]);

  if (loading) return <LoadingState message="Loading chart data…" />;

  if (bars.length === 0) {
    return (
      <div
        className="flex items-center justify-center text-zinc-500 text-sm"
        style={{ height }}
      >
        No data — click Fetch or Backfill to collect bars.
      </div>
    );
  }

  return <div ref={containerRef} style={{ height }} className="w-full" />;
}
