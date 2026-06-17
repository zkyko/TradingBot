import { apiFetch } from "./api";

export interface Stats {
  contracts: number;
  bars: number;
  quotes: number;
  market_trades: number;
  dom_events: number;
  realtime_running: boolean;
  realtime_subscribed: string[];
  last_bar_at: string | null;
  last_quote_at: string | null;
  last_trade_at: string | null;
}

export interface Health {
  api: string;
  auth: string;
}

export function fetchStats(): Promise<Stats> {
  return apiFetch<Stats>("/api/stats/");
}

export function fetchHealth(): Promise<Health> {
  return apiFetch<Health>("/api/stats/health");
}

export function startRealtime(): Promise<{ status: string; subscribed?: string[] }> {
  return apiFetch("/api/stats/realtime/start", { method: "POST" });
}

export function stopRealtime(): Promise<{ status: string }> {
  return apiFetch("/api/stats/realtime/stop", { method: "POST" });
}
