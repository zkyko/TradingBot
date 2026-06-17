import { apiFetch } from "./api";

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
  return apiFetch<Contract[]>("/api/contracts/");
}

export function syncContracts(): Promise<{ synced: number; message: string }> {
  return apiFetch("/api/contracts/sync", { method: "POST" });
}

export function searchContracts(text: string): Promise<{ contracts: Contract[] }> {
  return apiFetch<{ contracts: Contract[] }>(
    `/api/contracts/search/query?text=${encodeURIComponent(text)}`,
  );
}
