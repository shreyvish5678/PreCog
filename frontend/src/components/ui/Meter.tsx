import { formatPercent } from "@/lib/format";

type MeterProps = {
  label: string;
  value: number;
};

export function Meter({ label, value }: MeterProps) {
  const width = `${Math.max(0, Math.min(100, Math.round(value * 100)))}%`;

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-3 text-[11px] uppercase tracking-[0.18em] text-white/50">
        <span>{label}</span>
        <span className="mono">{formatPercent(value)}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-white/8">
        <div className="h-full rounded-full bg-gradient-to-r from-[#8bffc5] via-[#9cc7ff] to-[#ff7a45]" style={{ width }} />
      </div>
    </div>
  );
}
