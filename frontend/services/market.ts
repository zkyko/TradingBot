import { apiFetch } from "./api";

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
  return apiFetch<Bar[]>(`/api/market/bars/${encodeURIComponent(contractId)}?${params}`);
}

export function triggerFetch(
  contractId: string,
  timeframe: string,
  days: number,
): Promise<{ inserted: number }> {
  const params = new URLSearchParams({ timeframe, days: String(days) });
  return apiFetch<{ inserted: number }>(
    `/api/market/fetch/${encodeURIComponent(contractId)}?${params}`,
    { method: "POST" },
  );
}

export function backfillBars(
  contractId: string,
): Promise<{ results: Record<string, number> }> {
  return apiFetch<{ results: Record<string, number> }>(
    `/api/market/backfill/${encodeURIComponent(contractId)}`,
    { method: "POST" },
  );
}
