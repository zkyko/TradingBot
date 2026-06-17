"use client";

import type { Contract } from "../services/contracts";

interface Props {
  contracts: Contract[];
  value: string;
  onChange: (contractId: string) => void;
  disabled?: boolean;
}

export function ContractSelector({ contracts, value, onChange, disabled }: Props) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      disabled={disabled}
      className="bg-zinc-800 border border-zinc-700 text-zinc-100 text-sm rounded px-3 py-2 min-w-64 disabled:opacity-50"
    >
      {contracts.length === 0 && (
        <option value="">No contracts — sync first</option>
      )}
      {contracts.map((c) => (
        <option key={c.contractId} value={c.contractId}>
          {c.symbol} — {c.name}
        </option>
      ))}
    </select>
  );
}
