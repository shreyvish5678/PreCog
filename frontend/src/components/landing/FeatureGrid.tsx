import { BrainCircuit, Gauge, Network, ShieldAlert } from "lucide-react";

import { Panel } from "@/components/ui/Panel";

const features = [
  {
    icon: BrainCircuit,
    title: "First-person dossier compiler",
    body: "Each `persons/<name>` directory becomes a first-person agent package with memory, current state, bootstrap files, and hidden drivers.",
  },
  {
    icon: Gauge,
    title: "Explicit task-fit ranking",
    body: "The selector scores technical fit, urgency, outreach, ambiguity tolerance, stamina, collaboration, and pressure failure risk.",
  },
  {
    icon: Network,
    title: "Hermes-backed branch planning",
    body: "The orchestration loop asks Hermes on Codex for deeper action proposals while keeping final state and scoring owned by Python.",
  },
  {
    icon: ShieldAlert,
    title: "Failure-aware execution",
    body: "Every branch compares progress, burnout, confidence stability, relationship strain, and plan survivability before recommending a path.",
  },
];

export function FeatureGrid() {
  return (
    <section id="system" className="mx-auto grid max-w-7xl gap-6 px-5 py-16 md:px-8 lg:grid-cols-2">
      {features.map((feature) => (
        <Panel key={feature.title} className="rounded-[28px] p-6">
          <div className="space-y-5">
            <div className="w-fit rounded-2xl bg-white/6 p-3 text-[#9cc7ff]">
              <feature.icon className="h-5 w-5" />
            </div>
            <div className="space-y-3">
              <h2 className="text-2xl font-semibold text-white">{feature.title}</h2>
              <p className="max-w-xl text-sm leading-7 text-white/64">{feature.body}</p>
            </div>
          </div>
        </Panel>
      ))}
    </section>
  );
}
