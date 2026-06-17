const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    throw new Error(`API ${path} → ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

// ---------------------------------------------------------------------------
// Stats & health
// ---------------------------------------------------------------------------
export interface Stats {
  contracts: number;
  bars: number;
  quotes: number;
  market_trades: number;
  dom_events: number;
  realtime_running: boolean;
  realtime_subscribed: string[];
}

export function fetchStats(): Promise<Stats> {
  return apiFetch("/api/stats/");
}

export interface Health {
  api: string;
  auth: string;
}

export function fetchHealth(): Promise<Health> {
  return apiFetch("/api/stats/health");
}

// ---------------------------------------------------------------------------
// Contracts
// ---------------------------------------------------------------------------
export interface Contract {
  contractId: string;
  symbol: string;
  name: string;
  symbolId: string;
  tickSize: number;
  tickValue: number;
  active: boolean;
}

export function fetchContracts(): Promise<Contract[]> {
  return apiFetch("/api/contracts/");
}

export function syncContracts(): Promise<{ synced: number; message: string }> {
  return apiFetch("/api/contracts/sync", { method: "POST" });
}

// ---------------------------------------------------------------------------
// Market bars
// ---------------------------------------------------------------------------
export interface Bar {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  value: number; // volume
}

export function fetchBars(
  contractId: string,
  timeframe: string,
  start?: string,
  end?: string,
): Promise<Bar[]> {
  const params = new URLSearchParams({ timeframe });
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  return apiFetch(`/api/market/bars/${encodeURIComponent(contractId)}?${params}`);
}

export function triggerFetch(
  contractId: string,
  timeframe: string,
  days: number,
): Promise<{ inserted: number }> {
  const params = new URLSearchParams({ timeframe, days: String(days) });
  return apiFetch(
    `/api/market/fetch/${encodeURIComponent(contractId)}?${params}`,
    { method: "POST" },
  );
}

export function backfillBars(
  contractId: string,
): Promise<{ results: Record<string, number> }> {
  return apiFetch(`/api/market/backfill/${encodeURIComponent(contractId)}`, {
    method: "POST",
  });
}
