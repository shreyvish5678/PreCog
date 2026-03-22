import { BrainCircuit, Compass, Orbit } from "lucide-react";
import { Link, NavLink } from "react-router-dom";

import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  cn(
    "rounded-full px-4 py-2 text-sm font-medium transition-colors",
    isActive ? "bg-white/10 text-white" : "text-white/60 hover:text-white",
  );

export function Navbar() {
  return (
    <header className="sticky top-0 z-50 border-b border-white/8 bg-background/80 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-4 md:px-8">
        <Link to="/" className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-[#ff7a45] via-[#9cc7ff] to-[#8bffc5] text-slate-950 shadow-panel">
            <BrainCircuit className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-semibold uppercase tracking-[0.24em] text-white/55">PreCog</div>
            <div className="font-serif text-xl text-white">Replica Orchestrator</div>
          </div>
        </Link>

        <nav className="hidden items-center gap-2 md:flex">
          <NavLink to="/" className={navLinkClass}>
            Overview
          </NavLink>
          <NavLink to="/demo" className={navLinkClass}>
            Demo
          </NavLink>
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          <Badge>
            <Compass className="mr-2 h-3.5 w-3.5" />
            dossier-native
          </Badge>
          <Badge tone="good">
            <Orbit className="mr-2 h-3.5 w-3.5" />
            Hermes on Codex
          </Badge>
        </div>
      </div>
    </header>
  );
}
