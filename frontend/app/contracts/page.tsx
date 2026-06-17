"use client";

import { useEffect, useState } from "react";
import { fetchContracts, syncContracts, backfillBars, type Contract } from "../../services/api";

export default function ContractsPage() {
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function load() {
    const cs = await fetchContracts();
    setContracts(cs);
  }

  useEffect(() => {
    load();
  }, []);

  async function handleSync() {
    setLoading(true);
    setStatus("Syncing…");
    try {
      const result = await syncContracts();
      setStatus(result.message);
      await load();
    } catch {
      setStatus("Sync failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleBackfill(contractId: string) {
    setStatus(`Backfilling ${contractId}…`);
    try {
      const result = await backfillBars(contractId);
      const total = Object.values(result.results).reduce((a, b) => a + b, 0);
      setStatus(`Backfilled ${contractId}: ${total} new bars inserted`);
    } catch {
      setStatus("Backfill failed");
    }
  }

  return (
    <div className="p-8 space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold text-zinc-100">Contracts</h2>
        <button
          onClick={handleSync}
          disabled={loading}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-white text-sm rounded"
        >
          Sync from ProjectX
        </button>
      </div>

      {status && <p className="text-xs text-zinc-400">{status}</p>}

      {contracts.length === 0 ? (
        <div className="text-zinc-500 text-sm py-12 text-center">
          No contracts yet. Click &quot;Sync from ProjectX&quot; to pull available contracts.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-zinc-800">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-zinc-900 border-b border-zinc-800">
                <th className="text-left px-4 py-3 text-zinc-400 font-medium">Symbol</th>
                <th className="text-left px-4 py-3 text-zinc-400 font-medium">Name</th>
                <th className="text-left px-4 py-3 text-zinc-400 font-medium">Symbol ID</th>
                <th className="text-right px-4 py-3 text-zinc-400 font-medium">Tick Size</th>
                <th className="text-right px-4 py-3 text-zinc-400 font-medium">Tick Value</th>
                <th className="text-center px-4 py-3 text-zinc-400 font-medium">Active</th>
                <th className="text-center px-4 py-3 text-zinc-400 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800">
              {contracts.map((c) => (
                <tr key={c.contractId} className="hover:bg-zinc-900/50">
                  <td className="px-4 py-3 font-mono text-zinc-100">{c.symbol}</td>
                  <td className="px-4 py-3 text-zinc-300 max-w-xs truncate">{c.name}</td>
                  <td className="px-4 py-3 font-mono text-zinc-500 text-xs">{c.symbolId}</td>
                  <td className="px-4 py-3 text-right text-zinc-300">{c.tickSize}</td>
                  <td className="px-4 py-3 text-right text-zinc-300">${c.tickValue}</td>
                  <td className="px-4 py-3 text-center">
                    {c.active ? (
                      <span className="text-green-400">●</span>
                    ) : (
                      <span className="text-zinc-600">●</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-center">
                    <button
                      onClick={() => handleBackfill(c.contractId)}
                      className="text-xs text-blue-400 hover:text-blue-300 underline"
                    >
                      Backfill
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="text-xs text-zinc-600">
        {contracts.length} contract{contracts.length !== 1 ? "s" : ""} stored
      </p>
    </div>
  );
}
