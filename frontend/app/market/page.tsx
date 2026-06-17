"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import {
  fetchContracts,
  fetchBars,
  triggerFetch,
  backfillBars,
  fetchWeeklyProfile,
  fetchAsiaProfile,
  type Contract,
  type Bar,
  type VolumeProfile,
} from "../../services/api";
import { useWebSocket } from "../../services/websocket";
import { CandlestickChart } from "../../charts/CandlestickChart";

const TIMEFRAMES = ["1m", "5m", "15m", "1h", "1d"] as const;
type Timeframe = (typeof TIMEFRAMES)[number];

export default function MarketPage() {
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [timeframe, setTimeframe] = useState<Timeframe>("5m");
  const [bars, setBars] = useState<Bar[]>([]);
  const [liveBar, setLiveBar] = useState<Bar | null>(null);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [weeklyProfile, setWeeklyProfile] = useState<VolumeProfile | null>(null);
  const [asiaProfile, setAsiaProfile] = useState<VolumeProfile | null>(null);
  const selectedIdRef = useRef(selectedId);
  const timeframeRef = useRef(timeframe);
  const { lastMessage } = useWebSocket();

  useEffect(() => {
    fetchContracts().then((cs) => {
      setContracts(cs);
      // Default to MES, fall back to first contract
      const mes = cs.find((c) => c.contractId.includes(".MES."));
      setSelectedId((mes ?? cs[0])?.contractId ?? "");
    });
  }, []);

  const loadBars = useCallback(async () => {
    if (!selectedId) return;
    setLoading(true);
    try {
      const data = await fetchBars(selectedId, timeframe);
      setBars(data);
      setStatus(`${data.length} bars loaded`);

      // Fetch volume profiles whenever bars change
      fetchWeeklyProfile(selectedId).then(setWeeklyProfile).catch(() => setWeeklyProfile(null));
      fetchAsiaProfile(selectedId).then(setAsiaProfile).catch(() => setAsiaProfile(null));
    } catch {
      setStatus("Failed to load bars");
    } finally {
      setLoading(false);
    }
  }, [selectedId, timeframe]);

  useEffect(() => {
    loadBars();
  }, [loadBars]);

  // Keep refs in sync so WebSocket handler always sees latest values
  useEffect(() => { selectedIdRef.current = selectedId; }, [selectedId]);
  useEffect(() => { timeframeRef.current = timeframe; }, [timeframe]);

  // Handle incoming WebSocket bar_update / bar_closed messages
  useEffect(() => {
    if (!lastMessage) return;
    const msg = lastMessage as { type?: string; contract_id?: string; timeframe?: string; bar?: Bar };
    if (msg.contract_id !== selectedIdRef.current) return;
    if (msg.timeframe !== "1m") return;

    if (msg.type === "bar_update" && msg.bar) {
      // Update the developing bar (1m only – chart handles via series.update())
      if (timeframeRef.current === "1m") {
        setLiveBar(msg.bar);
      }
    }

    if (msg.type === "bar_closed" && msg.bar) {
      // A 1m bar just closed: append it to bars and clear liveBar
      setBars((prev) => {
        const last = prev[prev.length - 1];
        if (last && last.time === msg.bar!.time) {
          return [...prev.slice(0, -1), msg.bar!];
        }
        return [...prev, msg.bar!];
      });
      setLiveBar(null);
    }
  }, [lastMessage]);

  // Auto-refresh: pull latest bars from ProjectX periodically, then refresh the chart.
  // 1m uses a shorter interval so the lag stays under one bar.
  useEffect(() => {
    const intervalMs = timeframe === "1m" ? 30_000 : 60_000;
    const id = setInterval(async () => {
      const cid = selectedIdRef.current;
      const tf = timeframeRef.current;
      if (!cid) return;
      try {
        await triggerFetch(cid, tf, 1);
        const data = await fetchBars(cid, tf);
        setBars(data);
      } catch {
        try {
          const data = await fetchBars(cid, tf);
          setBars(data);
        } catch { /* ignore */ }
      }
    }, intervalMs);
    return () => clearInterval(id);
  }, [timeframe]);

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
          <CandlestickChart
            bars={bars}
            liveBar={liveBar}
            timeframe={timeframe}
            weeklyProfile={weeklyProfile}
            asiaProfile={asiaProfile}
            height={440}
          />
        )}
      </div>

      {/* Volume Profile stats */}
      {(weeklyProfile || asiaProfile) && (
        <div className="flex gap-6 flex-wrap">
          {weeklyProfile && (
            <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 text-xs space-y-1 min-w-[180px]">
              <p className="text-zinc-400 font-semibold mb-2">Weekly Profile</p>
              <div className="flex justify-between gap-4">
                <span className="text-zinc-500">POC</span>
                <span className="text-amber-400 font-mono">{weeklyProfile.poc.toFixed(2)}</span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-zinc-500">VAH</span>
                <span className="text-green-400 font-mono">{weeklyProfile.vah.toFixed(2)}</span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-zinc-500">VAL</span>
                <span className="text-red-400 font-mono">{weeklyProfile.val.toFixed(2)}</span>
              </div>
              <div className="flex justify-between gap-4 pt-1 border-t border-zinc-800">
                <span className="text-zinc-500">Bars</span>
                <span className="text-zinc-300 font-mono">{weeklyProfile.bar_count}</span>
              </div>
            </div>
          )}
          {asiaProfile && (
            <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 text-xs space-y-1 min-w-[180px]">
              <p className="text-zinc-400 font-semibold mb-2">Asia Session Profile</p>
              <div className="flex justify-between gap-4">
                <span className="text-zinc-500">POC</span>
                <span className="text-violet-400 font-mono">{asiaProfile.poc.toFixed(2)}</span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-zinc-500">VAH</span>
                <span className="text-emerald-300 font-mono">{asiaProfile.vah.toFixed(2)}</span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-zinc-500">VAL</span>
                <span className="text-rose-300 font-mono">{asiaProfile.val.toFixed(2)}</span>
              </div>
              <div className="flex justify-between gap-4 pt-1 border-t border-zinc-800">
                <span className="text-zinc-500">Bars</span>
                <span className="text-zinc-300 font-mono">{asiaProfile.bar_count}</span>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
