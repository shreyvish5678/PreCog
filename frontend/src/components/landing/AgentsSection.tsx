import { motion, useInView } from "framer-motion";
import { useRef, useState } from "react";

const layers = [
  {
    name: "Conscious self-view",
    role: "First-person visible layer",
    bullets: [
      "Identity lines written in the first person",
      "Perceived strengths and limitations",
      "Felt-state language for the response loop",
    ],
    note: "This is what the visible runtime sees when it responds or plans.",
  },
  {
    name: "Subconscious dossier",
    role: "Hidden appraisal layer",
    bullets: [
      "Hidden drivers and latent patterns",
      "Triggers, tensions, and contradiction pressure",
      "State schema used for hidden updates",
    ],
    note: "This layer shapes behavior, but it is not shown directly to the conscious runtime.",
  },
  {
    name: "State and memory",
    role: "Runtime continuity",
    bullets: [
      "Dynamic state model with stress, energy, motivation, and burnout",
      "Memory graph with episodic, semantic, social, and procedural entries",
      "Relationship adapters that shift collaboration behavior",
    ],
    note: "These components make branches drift differently under pressure instead of repeating one static persona.",
  },
  {
    name: "Runtime policy",
    role: "Execution posture",
    bullets: [
      "Allowed actions and strategy overlays",
      "Sandbox posture and branch loop rules",
      "Execution constraints for planning and simulation",
    ],
    note: "This is how each compiled replica stays behaviorally grounded inside the orchestrator.",
  },
];

export function AgentsSection() {
  const ref = useRef<HTMLElement | null>(null);
  const isInView = useInView(ref, { once: true, amount: 0.2 });
  const [selected, setSelected] = useState(0);
  const layer = layers[selected];

  return (
    <section id="agents" ref={ref} className="relative px-6 py-32">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 16, filter: "blur(4px)" }}
          animate={isInView ? { opacity: 1, y: 0, filter: "blur(0)" } : {}}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
          className="mb-20"
        >
          <p className="mb-3 font-mono text-[11px] uppercase tracking-widest text-primary">Constructed replicas</p>
          <h2 className="max-w-xl text-3xl font-bold leading-tight md:text-4xl">A compiled agent is more than a prompt</h2>
        </motion.div>

        <div className="grid gap-6 md:grid-cols-[280px_1fr]">
          <div className="space-y-1">
            {layers.map((item, index) => (
              <motion.button
                key={item.name}
                initial={{ opacity: 0, x: -16 }}
                animate={isInView ? { opacity: 1, x: 0 } : {}}
                transition={{ duration: 0.5, delay: 0.3 + index * 0.08, ease: [0.16, 1, 0.3, 1] }}
                onClick={() => setSelected(index)}
                className={`w-full rounded border p-4 text-left transition-all duration-200 active:scale-[0.98] ${
                  selected === index
                    ? "border-primary/30 bg-card glow-border"
                    : "border-transparent hover:border-border hover:bg-card/50"
                }`}
              >
                <div className="mb-1 flex items-center justify-between">
                  <span className="font-mono text-sm font-medium text-text-bright">{item.name}</span>
                </div>
                <span className="font-mono text-[11px] text-text-dim">{item.role}</span>
              </motion.button>
            ))}
          </div>

          <motion.div
            key={layer.name}
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
            className="rounded border border-border bg-card p-6"
          >
            <div className="mb-6 flex items-start justify-between">
              <div>
                <h3 className="font-mono text-lg font-semibold text-text-bright">{layer.name}</h3>
                <p className="mt-1 font-mono text-xs text-muted-foreground">{layer.role}</p>
              </div>
              <div className="rounded border border-primary/20 bg-primary/5 px-3 py-1.5">
                <span className="font-mono text-xs text-primary">compiled artifact</span>
              </div>
            </div>

            <div className="mb-6">
              <p className="mb-3 font-mono text-[10px] uppercase tracking-wider text-text-dim">What it contains</p>
              <div className="space-y-2">
                {layer.bullets.map((bullet) => (
                  <div key={bullet} className="flex items-center gap-2">
                    <div className="h-1 w-1 rounded-full bg-primary/60" />
                    <span className="font-mono text-[11px] leading-relaxed text-text-dim">{bullet}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded border border-border bg-secondary/20 p-4">
              <p className="mb-2 font-mono text-[10px] uppercase tracking-wider text-primary">Why it matters</p>
              <p className="text-sm leading-relaxed text-muted-foreground">{layer.note}</p>
            </div>

            <div className="mt-6 grid gap-4 md:grid-cols-2">
              <div className="rounded border border-border bg-secondary/20 p-3">
                <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-primary">Workspace bootstrap</p>
                <p className="font-mono text-[11px] text-text-dim">`AGENTS.md`, `SOUL.md`, `IDENTITY.md`, `MEMORY.md`, `CURRENT_STATE.md`</p>
              </div>
              <div className="rounded border border-border bg-secondary/20 p-3">
                <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-primary">Runtime result</p>
                <p className="font-mono text-[11px] text-text-dim">The same compiled package can be ranked, simulated, branched, and evaluated.</p>
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
