import { ArrowRight, Route, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";

import { Panel } from "@/components/ui/Panel";

const flow = [
  "Compile dossiers or chat-derived context into replicas",
  "Rank who should lead the task",
  "Map collaboration roles and handoffs",
  "Branch the best candidate into multiple futures",
  "Reverse the winning branch into a playbook",
];

export function ScenarioStrip() {
  return (
    <section className="mx-auto max-w-7xl px-5 pb-24 pt-8 md:px-8">
      <Panel className="rounded-[34px] p-7 md:p-8">
        <div className="grid gap-7 lg:grid-cols-[0.92fr_1.08fr] lg:items-center">
          <div className="space-y-4">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 text-[11px] uppercase tracking-[0.22em] text-white/56">
              <Sparkles className="h-3.5 w-3.5" />
              Full workflow
            </div>
            <h2 className="text-3xl font-semibold text-white md:text-4xl">
              The product is designed to answer one uncomfortable question: who should actually do this?
            </h2>
            <p className="max-w-xl text-sm leading-7 text-white/64">
              Not just who looks strongest in the abstract, but who fits the deadline, where the handoffs break, and
              what the best survivable execution path looks like after branch search.
            </p>
            <Link
              to="/demo"
              className="inline-flex items-center gap-2 rounded-full border border-white/12 px-5 py-3 text-sm font-semibold text-white transition-colors hover:border-white/25 hover:bg-white/6"
            >
              Open the live orchestrator
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid gap-3">
            {flow.map((item, index) => (
              <div key={item} className="flex items-center gap-3 rounded-[22px] border border-white/8 bg-white/5 p-4">
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-[#8bffc5] to-[#9cc7ff] text-sm font-bold text-slate-950">
                  {index + 1}
                </div>
                <div className="flex-1 text-sm font-medium text-white">{item}</div>
                {index < flow.length - 1 && <Route className="h-4 w-4 text-white/35" />}
              </div>
            ))}
          </div>
        </div>
      </Panel>
    </section>
  );
}
