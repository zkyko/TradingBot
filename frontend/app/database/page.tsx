"use client";

import { useEffect, useState } from "react";
import { fetchStats, fetchHealth, type Stats, type Health } from "../../services/api";

function Row({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800 last:border-b-0">
      <span className="text-sm text-zinc-400">{label}</span>
      <span className="text-sm font-mono text-zinc-100">
        {typeof value === "number" ? value.toLocaleString() : value}
      </span>
    </div>
  );
}

export default function DatabasePage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [health, setHealth] = useState<Health | null>(null);

  async function load() {
    const [s, h] = await Promise.all([fetchStats(), fetchHealth()]);
    setStats(s);
    setHealth(h);
  }

  useEffect(() => {
    load();
    const id = setInterval(load, 10_000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="p-8 space-y-8 max-w-xl">
      <h2 className="text-xl font-semibold text-zinc-100">Database</h2>

      {/* Health */}
      <section>
        <h3 className="text-sm font-medium text-zinc-400 mb-3 uppercase tracking-wider">
          Health
        </h3>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg">
          <Row label="Backend API" value={health?.api ?? "–"} />
          <Row label="ProjectX Auth" value={health?.auth ?? "–"} />
          <Row
            label="Realtime Collector"
            value={stats?.realtime_running ? "running" : "stopped"}
          />
        </div>
      </section>

      {/* Row counts */}
      <section>
        <h3 className="text-sm font-medium text-zinc-400 mb-3 uppercase tracking-wider">
          Row Counts
        </h3>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg">
          <Row label="contracts" value={stats?.contracts ?? "–"} />
          <Row label="bars" value={stats?.bars ?? "–"} />
          <Row label="quotes" value={stats?.quotes ?? "–"} />
          <Row label="market_trades" value={stats?.market_trades ?? "–"} />
          <Row label="dom_events" value={stats?.dom_events ?? "–"} />
        </div>
      </section>

      <button
        onClick={load}
        className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-sm rounded"
      >
        Refresh
      </button>
    </div>
  );
}
