import { apiFetch } from "./api";

export interface ProfileRow {
  price_low: number;
  price_high: number;
  up_volume: number;
  down_volume: number;
  total_volume: number;
}

export interface VolumeProfile {
  profile_type: "weekly" | "asia";
  contract_id: string;
  start_time: string;
  end_time: string;
  timeframe_used: string;
  bar_count: number;
  poc: number;
  vah: number;
  val: number;
  total_volume: number;
  rows: ProfileRow[];
}

export function fetchWeeklyProfile(
  contractId: string,
  rows = 1000,
  valueArea = 70,
): Promise<VolumeProfile> {
  const params = new URLSearchParams({
    contract_id: contractId,
    rows: String(rows),
    value_area: String(valueArea),
  });
  return apiFetch<VolumeProfile>(`/api/analytics/profile/weekly?${params}`);
}

export function fetchAsiaProfile(
  contractId: string,
  rows = 1000,
  valueArea = 70,
): Promise<VolumeProfile> {
  const params = new URLSearchParams({
    contract_id: contractId,
    rows: String(rows),
    value_area: String(valueArea),
  });
  return apiFetch<VolumeProfile>(`/api/analytics/profile/asia?${params}`);
}
