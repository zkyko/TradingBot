"use client";

import { useEffect, useState } from "react";
import { fetchStats, fetchHealth, startRealtime, stopRealtime, type Stats, type Health } from "../services/api";

function StatusBadge({ ok }: { ok: boolean }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-medium ${
        ok ? "bg-green-900 text-green-300" : "bg-red-900 text-red-300"
      }`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${ok ? "bg-green-400" : "bg-red-400"}`} />
      {ok ? "OK" : "Error"}
    </span>
  );
}

function StatCard({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
      <p className="text-xs text-zinc-500 uppercase tracking-wide">{label}</p>
      <p className="text-3xl font-semibold text-zinc-100 mt-1">
        {typeof value === "number" ? value.toLocaleString() : value}
      </p>
    </div>
  );
}

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  async function load() {
    try {
      const [s, h] = await Promise.all([fetchStats(), fetchHealth()]);
      setStats(s);
      setHealth(h);
      setLastUpdated(new Date().toLocaleTimeString());
      setError(null);
    } catch (e) {
      setError("Backend unreachable – is uvicorn running on port 8000?");
    }
  }

  useEffect(() => {
    load();
    const id = setInterval(load, 15_000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="p-8 space-y-8 max-w-4xl">
      <div>
        <h2 className="text-xl font-semibold text-zinc-100">Dashboard</h2>
        {lastUpdated && (
          <p className="text-xs text-zinc-500 mt-0.5">Last updated {lastUpdated}</p>
        )}
      </div>

      {error && (
        <div className="bg-red-950 border border-red-800 rounded p-4 text-red-300 text-sm">
          {error}
        </div>
      )}

      {/* API Status */}
      <section>
        <h3 className="text-sm font-medium text-zinc-400 mb-3 uppercase tracking-wider">
          API Status
        </h3>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg divide-y divide-zinc-800">
          <div className="flex items-center justify-between px-4 py-3">
            <span className="text-sm text-zinc-300">Backend</span>
            <StatusBadge ok={health?.api === "online"} />
          </div>
          <div className="flex items-center justify-between px-4 py-3">
            <span className="text-sm text-zinc-300">ProjectX Auth</span>
            <StatusBadge ok={health?.auth === "ok"} />
          </div>
          <div className="flex items-center justify-between px-4 py-3">
            <span className="text-sm text-zinc-300">Realtime Collector</span>
            <div className="flex items-center gap-2">
              <StatusBadge ok={stats?.realtime_running ?? false} />
              {stats && (
                <button
                  onClick={async () => {
                    try {
                      if (stats.realtime_running) {
                        await stopRealtime();
                      } else {
                        await startRealtime();
                      }
                      await load();
                    } catch {
                      /* ignore */
                    }
                  }}
                  className={`px-2 py-0.5 text-xs rounded font-medium ${
                    stats.realtime_running
                      ? "bg-zinc-700 hover:bg-zinc-600 text-zinc-300"
                      : "bg-blue-700 hover:bg-blue-600 text-white"
                  }`}
                >
                  {stats.realtime_running ? "Stop" : "Start"}
                </button>
              )}
            </div>
          </div>
        </div>
        {stats?.realtime_subscribed && stats.realtime_subscribed.length > 0 && (
          <p className="text-xs text-zinc-500 mt-2">
            Subscribed: {stats.realtime_subscribed.join(", ")}
          </p>
        )}
      </section>

      {/* Record Counts */}
      <section>
        <h3 className="text-sm font-medium text-zinc-400 mb-3 uppercase tracking-wider">
          Records Collected
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
          <StatCard label="Contracts" value={stats?.contracts ?? "–"} />
          <StatCard label="Bars" value={stats?.bars ?? "–"} />
          <StatCard label="Quotes" value={stats?.quotes ?? "–"} />
          <StatCard label="Market Trades" value={stats?.market_trades ?? "–"} />
          <StatCard label="DOM Events" value={stats?.dom_events ?? "–"} />
        </div>
      </section>
    </div>
  );
}

