interface StatusCardProps {
  label: string;
  value: number | string;
  sub?: string;
}

export function StatusCard({ label, value, sub }: StatusCardProps) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
      <p className="text-xs text-zinc-500 uppercase tracking-wide">{label}</p>
      <p className="text-3xl font-semibold text-zinc-100 mt-1">
        {typeof value === "number" ? value.toLocaleString() : value}
      </p>
      {sub && <p className="text-xs text-zinc-600 mt-1">{sub}</p>}
    </div>
  );
}

interface StatusBadgeProps {
  ok: boolean;
  labelOk?: string;
  labelErr?: string;
}

export function StatusBadge({ ok, labelOk = "OK", labelErr = "Error" }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-medium ${
        ok ? "bg-green-900 text-green-300" : "bg-red-900 text-red-300"
      }`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${ok ? "bg-green-400 animate-pulse" : "bg-red-400"}`} />
      {ok ? labelOk : labelErr}
    </span>
  );
}

interface StatusRowProps {
  label: string;
  ok: boolean;
  detail?: string;
  labelOk?: string;
  labelErr?: string;
}

export function StatusRow({ label, ok, detail, labelOk, labelErr }: StatusRowProps) {
  return (
    <div className="flex items-center justify-between px-4 py-3">
      <div>
        <span className="text-sm text-zinc-300">{label}</span>
        {detail && <p className="text-xs text-zinc-600 mt-0.5">{detail}</p>}
      </div>
      <StatusBadge ok={ok} labelOk={labelOk} labelErr={labelErr} />
    </div>
  );
}
