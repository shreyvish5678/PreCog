import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

type BadgeProps = {
  children: ReactNode;
  tone?: "default" | "good" | "warn" | "bad";
  className?: string;
};

export function Badge({ children, tone = "default", className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em]",
        tone === "good" && "border-emerald-300/20 bg-emerald-300/10 text-emerald-100",
        tone === "warn" && "border-amber-300/20 bg-amber-300/10 text-amber-100",
        tone === "bad" && "border-rose-300/20 bg-rose-300/10 text-rose-100",
        tone === "default" && "border-white/10 bg-white/5 text-white/70",
        className,
      )}
    >
      {children}
    </span>
  );
}
