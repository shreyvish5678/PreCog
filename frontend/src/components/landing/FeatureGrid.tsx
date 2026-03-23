import { BrainCircuit, Gauge, Network, ShieldAlert } from "lucide-react";

import { Panel } from "@/components/ui/Panel";

const features = [
  {
    icon: BrainCircuit,
    title: "Dossier and corpus compilers",
    body: "Local `persons/` folders become first-person agent packages. Chat logs can also be compiled through the corpus path, with optional RocketRide enrichment for people-context extraction.",
  },
  {
    icon: Gauge,
    title: "Explicit fit ranking",
    body: "The selector scores technical fit, urgency, outreach, ambiguity tolerance, persistence, collaboration, and pressure failure risk before deep simulation starts.",
  },
  {
    icon: Network,
    title: "Hermes + Gemini runtime stack",
    body: "Gemini powers backend reasoning and reflection, while Hermes on Codex contributes agentic planning proposals for the branch search loop.",
  },
  {
    icon: ShieldAlert,
    title: "Failure-aware branch search",
    body: "Each sandbox branch tracks progress, quality, burnout drift, confidence, relationship risk, and survivability before recommending a final path.",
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
