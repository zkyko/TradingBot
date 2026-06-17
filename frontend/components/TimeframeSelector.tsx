"use client";

export const TIMEFRAMES = ["1m", "5m", "15m", "1h", "1d"] as const;
export type Timeframe = (typeof TIMEFRAMES)[number];

interface Props {
  value: Timeframe;
  onChange: (tf: Timeframe) => void;
  disabled?: boolean;
}

export function TimeframeSelector({ value, onChange, disabled }: Props) {
  return (
    <div className="flex rounded overflow-hidden border border-zinc-700">
      {TIMEFRAMES.map((tf) => (
        <button
          key={tf}
          onClick={() => onChange(tf)}
          disabled={disabled}
          className={`px-3 py-2 text-sm transition-colors disabled:opacity-50 ${
            value === tf
              ? "bg-blue-600 text-white"
              : "bg-zinc-800 text-zinc-400 hover:bg-zinc-700 hover:text-zinc-100"
          }`}
        >
          {tf}
        </button>
      ))}
    </div>
  );
}
