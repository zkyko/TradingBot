"use client";

import { useEffect, useState, useCallback } from "react";
import {
  fetchContracts,
  fetchBars,
  triggerFetch,
  backfillBars,
  type Contract,
  type Bar,
} from "../../services/api";
import { CandlestickChart } from "../../charts/CandlestickChart";

const TIMEFRAMES = ["1m", "5m", "15m", "1h", "1d"] as const;
type Timeframe = (typeof TIMEFRAMES)[number];

export default function MarketPage() {
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [timeframe, setTimeframe] = useState<Timeframe>("5m");
  const [bars, setBars] = useState<Bar[]>([]);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    fetchContracts().then((cs) => {
      setContracts(cs);
      if (cs.length > 0) setSelectedId(cs[0].contractId);
    });
  }, []);

  const loadBars = useCallback(async () => {
    if (!selectedId) return;
    setLoading(true);
    try {
      const data = await fetchBars(selectedId, timeframe);
      setBars(data);
      setStatus(`${data.length} bars loaded`);
    } catch {
      setStatus("Failed to load bars");
    } finally {
      setLoading(false);
    }
  }, [selectedId, timeframe]);

  useEffect(() => {
    loadBars();
  }, [loadBars]);

  async function handleFetch() {
    if (!selectedId) return;
    setStatus("Fetching from ProjectX...");
    try {
      const result = await triggerFetch(selectedId, timeframe, 7);
      setStatus(`Fetched. ${result.inserted} new bars inserted.`);
      await loadBars();
    } catch {
      setStatus("Fetch failed");
    }
  }

  async function handleBackfill() {
    if (!selectedId) return;
    setStatus("Running 30-day backfill...");
    try {
      const result = await backfillBars(selectedId);
      const total = Object.values(result.results).reduce((a, b) => a + b, 0);
      setStatus(`Backfill complete. ${total} new bars inserted.`);
      await loadBars();
    } catch {
      setStatus("Backfill failed");
    }
  }

  return (
    <div className="p-8 space-y-6">
      <h2 className="text-xl font-semibold text-zinc-100">Market</h2>

      {/* Controls */}
      <div className="flex flex-wrap gap-3 items-center">
        <select
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          className="bg-zinc-800 border border-zinc-700 text-zinc-100 text-sm rounded px-3 py-2 min-w-52"
        >
          {contracts.length === 0 && (
            <option value="">No contracts – sync first</option>
          )}
          {contracts.map((c) => (
            <option key={c.contractId} value={c.contractId}>
              {c.symbol} – {c.name}
            </option>
          ))}
        </select>

        <div className="flex rounded overflow-hidden border border-zinc-700">
          {TIMEFRAMES.map((tf) => (
            <button
              key={tf}
              onClick={() => setTimeframe(tf)}
              className={`px-3 py-2 text-sm ${
                timeframe === tf
                  ? "bg-blue-600 text-white"
                  : "bg-zinc-800 text-zinc-400 hover:bg-zinc-700 hover:text-zinc-100"
              }`}
            >
              {tf}
            </button>
          ))}
        </div>

        <button
          onClick={handleFetch}
          disabled={loading || !selectedId}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-white text-sm rounded"
        >
          Fetch 7d
        </button>

        <button
          onClick={handleBackfill}
          disabled={loading || !selectedId}
          className="px-4 py-2 bg-zinc-700 hover:bg-zinc-600 disabled:opacity-40 text-white text-sm rounded"
        >
          Backfill 30d
        </button>
      </div>

      {status && (
        <p className="text-xs text-zinc-400">{status}</p>
      )}

      {/* Chart */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
        {bars.length === 0 ? (
          <div className="flex items-center justify-center h-96 text-zinc-500 text-sm">
            {loading ? "Loading…" : "No data. Click Fetch or Backfill to collect bars."}
          </div>
        ) : (
          <CandlestickChart bars={bars} height={440} />
        )}
      </div>
    </div>
  );
}
