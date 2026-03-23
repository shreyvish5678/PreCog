import { motion, useInView } from "framer-motion";
import { useRef } from "react";

const stages = [
  {
    id: "ingest",
    label: "Input ingestion",
    detail: "Start from local dossiers or communication logs. Preserve structure, file boundaries, and source traceability.",
    metrics: ["persons/ or corpus root", "local-first", "traceable inputs"],
  },
  {
    id: "rocketride",
    label: "Optional RocketRide enrichment",
    detail: "On the chat-log path, RocketRide can transform raw communications into structured people context before compilation.",
    metrics: ["chat-log only", "optional", "structured person context"],
  },
  {
    id: "compile",
    label: "Replica compilation",
    detail: "Compile each person into identity, ability, relationships, state, memory, conscious self-view, subconscious dossier, and runtime policy.",
    metrics: ["first-person package", "bootstrap files", "memory graph"],
  },
  {
    id: "rank",
    label: "Task-fit ranking",
    detail: "Score who should lead based on explicit dimensions like technical fit, urgency, outreach, ambiguity tolerance, and pressure failure risk.",
    metrics: ["ranked candidates", "fit rationale", "failure mode"],
  },
  {
    id: "branch",
    label: "Sandbox branch search",
    detail: "Run isolated execution branches with attempted actions, environment responses, hidden-state drift, and branch-local artifacts.",
    metrics: ["Hermes-backed planning", "simulated environment", "artifact ledger"],
  },
  {
    id: "playbook",
    label: "Execution playbook",
    detail: "Choose the strongest branch and reverse it into ordered steps, checkpoints, fallbacks, and expected deliverables.",
    metrics: ["winning branch", "role split", "real playbook"],
  },
];

export function PipelineSection() {
  const ref = useRef<HTMLElement | null>(null);
  const isInView = useInView(ref, { once: true, amount: 0.2 });

  return (
    <section id="pipeline" ref={ref} className="relative px-6 py-32">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 16, filter: "blur(4px)" }}
          animate={isInView ? { opacity: 1, y: 0, filter: "blur(0)" } : {}}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
          className="mb-20"
        >
          <p className="mb-3 font-mono text-[11px] uppercase tracking-widest text-primary">Processing pipeline</p>
          <h2 className="max-w-xl text-3xl font-bold leading-tight md:text-4xl">From human context to an execution verdict</h2>
        </motion.div>

        <div className="relative">
          <motion.div
            initial={{ scaleY: 0 }}
            animate={isInView ? { scaleY: 1 } : {}}
            transition={{ duration: 1.4, delay: 0.3, ease: [0.16, 1, 0.3, 1] }}
            className="absolute bottom-0 left-[19px] top-0 hidden w-px origin-top bg-border md:block"
          />

          <div className="space-y-2">
            {stages.map((stage, index) => (
              <motion.div
                key={stage.id}
                initial={{ opacity: 0, x: -20, filter: "blur(4px)" }}
                animate={isInView ? { opacity: 1, x: 0, filter: "blur(0)" } : {}}
                transition={{ duration: 0.6, delay: 0.38 + index * 0.1, ease: [0.16, 1, 0.3, 1] }}
                className="group relative flex gap-6 md:gap-10"
              >
                <div className="relative z-10 mt-1 flex-shrink-0">
                  <div className="flex h-10 w-10 items-center justify-center rounded border border-border bg-card transition-colors duration-300 group-hover:border-primary/40">
                    <span className="font-mono text-[10px] text-muted-foreground transition-colors duration-300 group-hover:text-primary">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                  </div>
                </div>

                <div className="flex-1 rounded border border-border bg-card/50 p-5 transition-all duration-300 group-hover:border-primary/20 group-hover:glow-border">
                  <h3 className="mb-2 font-mono text-sm font-semibold text-text-bright">{stage.label}</h3>
                  <p className="mb-4 max-w-lg text-sm leading-relaxed text-muted-foreground">{stage.detail}</p>
                  <div className="flex flex-wrap gap-3">
                    {stage.metrics.map((metric) => (
                      <span key={metric} className="rounded border border-border bg-secondary/30 px-2.5 py-1 font-mono text-[10px] tracking-wider text-text-dim">
                        {metric}
                      </span>
                    ))}
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
