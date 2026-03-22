import { motion } from "framer-motion";
import { ArrowRight, GitBranchPlus, Radar, Users2 } from "lucide-react";
import { Link } from "react-router-dom";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";

const metrics = [
  { label: "Source of truth", value: "persons/" },
  { label: "Lead selection", value: "rank + rationale" },
  { label: "Execution path", value: "sandbox branches" },
];

export function HeroSection() {
  return (
    <section className="relative overflow-hidden px-5 pb-20 pt-16 md:px-8 md:pt-24">
      <div className="pointer-events-none absolute inset-0 deck-grid opacity-30" />
      <div className="pointer-events-none absolute inset-0 deck-noise opacity-40" />
      <div className="pointer-events-none absolute inset-0 deck-vignette" />

      <div className="relative z-10 mx-auto grid max-w-7xl gap-10 xl:grid-cols-[0.95fr_1.05fr]">
        <div className="space-y-7">
          <Badge tone="good">Deep personal analysis meets branch simulation</Badge>
          <div className="space-y-5">
            <h1 className="max-w-4xl text-5xl font-semibold leading-[0.95] text-white md:text-7xl">
              Rank the right owner, simulate the team, then reverse the winning branch into execution.
            </h1>
            <p className="max-w-2xl text-base leading-8 text-white/68 md:text-lg">
              PreCog turns dossier files into first-person agents, scores who should lead a task, models collaboration risk,
              runs isolated futures, and gives you the version of the plan most likely to survive pressure.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Link
              to="/demo"
              className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-6 py-3 text-sm font-semibold text-slate-950 transition-transform hover:-translate-y-0.5"
            >
              Open live demo
              <ArrowRight className="h-4 w-4" />
            </Link>
            <a href="#system" className="rounded-full border border-white/12 px-6 py-3 text-sm font-semibold text-white/76 hover:text-white">
              See the system
            </a>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            {metrics.map((metric) => (
              <Panel key={metric.label} className="space-y-2 rounded-[22px] p-4">
                <div className="text-[11px] uppercase tracking-[0.22em] text-white/46">{metric.label}</div>
                <div className="text-lg font-semibold text-white">{metric.value}</div>
              </Panel>
            ))}
          </div>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 28 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
          className="grid gap-4"
        >
          <Panel className="overflow-hidden rounded-[30px] p-0">
            <div className="grid gap-0 md:grid-cols-[1.08fr_0.92fr]">
              <div className="space-y-5 border-b border-white/8 p-6 md:border-b-0 md:border-r">
                <div className="flex items-center gap-3">
                  <div className="rounded-2xl bg-[#8bffc5]/12 p-3 text-[#8bffc5]">
                    <Users2 className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Lead selection</div>
                    <div className="text-xl font-semibold text-white">Who should own this sprint?</div>
                  </div>
                </div>
                <div className="space-y-3 text-sm leading-7 text-white/64">
                  <p>Score technical fit, urgency fit, outreach strength, ambiguity tolerance, stamina, collaboration, and failure risk.</p>
                  <p>Then turn that into a role split instead of a one-line ranking.</p>
                </div>
              </div>
              <div className="space-y-5 p-6">
                <div className="flex items-center gap-3">
                  <div className="rounded-2xl bg-[#ff7a45]/12 p-3 text-[#ff7a45]">
                    <GitBranchPlus className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Future search</div>
                    <div className="text-xl font-semibold text-white">What happens if this goes wrong?</div>
                  </div>
                </div>
                <div className="space-y-4 text-sm leading-7 text-white/64">
                  <p>Branch the task into multiple sandbox futures, let the environment validate each move, and preserve the best path.</p>
                </div>
              </div>
            </div>
          </Panel>

          <div className="grid gap-4 md:grid-cols-3">
            {[
              {
                icon: Radar,
                title: "Evidence-backed",
                body: "Every recommendation is grounded in the dossier instead of generic personality labels.",
              },
              {
                icon: Users2,
                title: "Collaboration aware",
                body: "Role splits include handoffs, risks, and who should stay scoped instead of all-hands chaos.",
              },
              {
                icon: GitBranchPlus,
                title: "Branch native",
                body: "The UI exposes branch traces, backend notes, hidden-state drift, and the final playbook.",
              },
            ].map((item) => (
              <Panel key={item.title} className="space-y-3 rounded-[24px] p-5">
                <div className="w-fit rounded-2xl bg-white/6 p-3 text-white">
                  <item.icon className="h-5 w-5" />
                </div>
                <div className="text-lg font-semibold text-white">{item.title}</div>
                <p className="text-sm leading-7 text-white/62">{item.body}</p>
              </Panel>
            ))}
          </div>
        </motion.div>
      </div>
    </section>
  );
}
