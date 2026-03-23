import { motion, useInView } from "framer-motion";
import { useRef } from "react";

const artifacts = [
  "person_core",
  "ability_profile",
  "relationship_adapters",
  "state_model",
  "style_profile",
  "memory_graph",
  "conscious_self_view",
  "subconscious_dossier",
  "runtime_policy",
  "execution_playbook",
];

const endpoints = [
  { method: "POST", path: "/dossiers/compile", desc: "Compile local dossier folders into replica packages" },
  { method: "POST", path: "/tasks/rank", desc: "Return ranked candidates with explicit fit scores" },
  { method: "POST", path: "/orchestrations", desc: "Run ranking + branch simulation + playbook synthesis" },
  { method: "POST", path: "/backends/ensure", desc: "Check Hermes / Python agent stack status" },
  { method: "POST", path: "/corpora/{id}/compile", desc: "Compile chat logs, optionally with RocketRide enrichment" },
  { method: "POST", path: "/replicas/{id}/simulate", desc: "Run direct task simulation for a compiled replica" },
  { method: "POST", path: "/replicas/{id}/branches", desc: "Compare isolated strategy branches" },
];

export function ArchitectureSection() {
  const ref = useRef<HTMLElement | null>(null);
  const isInView = useInView(ref, { once: true, amount: 0.2 });

  return (
    <section ref={ref} className="relative border-t border-border px-6 py-32">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 16, filter: "blur(4px)" }}
          animate={isInView ? { opacity: 1, y: 0, filter: "blur(0)" } : {}}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
          className="mb-16"
        >
          <p className="mb-3 font-mono text-[11px] uppercase tracking-widest text-primary">System architecture</p>
          <h2 className="max-w-xl text-3xl font-bold leading-tight md:text-4xl">Stable interfaces, deep runtime state</h2>
        </motion.div>

        <div className="grid gap-8 md:grid-cols-2">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={isInView ? { opacity: 1, y: 0 } : {}}
            transition={{ duration: 0.6, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
          >
            <p className="mb-4 font-mono text-[10px] uppercase tracking-wider text-text-dim">Runtime API</p>
            <div className="overflow-hidden rounded border border-border bg-card">
              {endpoints.map((endpoint, index) => (
                <div
                  key={endpoint.path}
                  className={`flex items-start gap-3 px-4 py-3 transition-colors duration-150 hover:bg-secondary/20 ${
                    index < endpoints.length - 1 ? "border-b border-border" : ""
                  }`}
                >
                  <span className={`mt-0.5 w-12 flex-shrink-0 font-mono text-[10px] font-semibold ${endpoint.method === "GET" ? "text-primary" : "text-[#ffe28f]"}`}>
                    {endpoint.method}
                  </span>
                  <div>
                    <p className="font-mono text-xs text-text-bright">{endpoint.path}</p>
                    <p className="mt-0.5 font-mono text-[10px] text-text-dim">{endpoint.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={isInView ? { opacity: 1, y: 0 } : {}}
            transition={{ duration: 0.6, delay: 0.35, ease: [0.16, 1, 0.3, 1] }}
          >
            <p className="mb-4 font-mono text-[10px] uppercase tracking-wider text-text-dim">Compiled artifacts per replica</p>
            <div className="grid grid-cols-2 gap-2">
              {artifacts.map((artifact, index) => (
                <motion.div
                  key={artifact}
                  initial={{ opacity: 0 }}
                  animate={isInView ? { opacity: 1 } : {}}
                  transition={{ delay: 0.5 + index * 0.05 }}
                  className="rounded border border-border bg-card px-3 py-2.5 transition-colors duration-200 hover:border-primary/20"
                >
                  <span className="font-mono text-[11px] text-muted-foreground">{artifact}</span>
                </motion.div>
              ))}
            </div>

            <div className="mt-6 rounded border border-border bg-card p-4">
              <p className="mb-3 font-mono text-[10px] uppercase tracking-wider text-primary">Backend stack</p>
              <div className="space-y-2">
                {[
                  "Gemini powers backend reasoning and reflection",
                  "Hermes on Codex proposes deeper branch actions",
                  "Python owns branch state, scoring, and artifact persistence",
                  "RocketRide is optional and scoped to chat-log people-context extraction",
                ].map((item) => (
                  <div key={item} className="flex items-center gap-2">
                    <div className="h-1 w-1 rounded-full bg-primary/60" />
                    <span className="font-mono text-[11px] text-text-dim">{item}</span>
                  </div>
                ))}
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
