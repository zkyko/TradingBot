export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    throw new Error(`API ${path} → ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

// Re-export everything from split modules for backward compatibility
export type { Stats, Health } from "./stats";
export { fetchStats, fetchHealth, startRealtime, stopRealtime } from "./stats";
export type { Contract } from "./contracts";
export { fetchContracts, syncContracts, searchContracts } from "./contracts";
export type { Bar } from "./market";
export { fetchBars, triggerFetch, backfillBars } from "./market";
export type { VolumeProfile, ProfileRow } from "./analytics";
export { fetchWeeklyProfile, fetchAsiaProfile } from "./analytics";
