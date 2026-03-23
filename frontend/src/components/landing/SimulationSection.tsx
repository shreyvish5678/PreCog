import { AnimatePresence, motion, useInView } from "framer-motion";
import { useEffect, useRef, useState } from "react";

const chatSteps = [
  { role: "user", text: "We need a websocket loop, stable demo, and same-day outreach. Who should lead, and what is the safest winning plan?" },
  { role: "system", text: "Compiling dossier context and checking backend stack." },
  { role: "system", text: "Ranking candidates across technical fit, urgency, outreach, ambiguity tolerance, stamina, collaboration, and failure risk." },
  { role: "system", text: "Selecting the top candidate, branching multiple strategies, and scoring total outcome instead of raw progress." },
];

const strategies = [
  {
    id: "safe_mvp",
    label: "safe_mvp",
    output: "Cuts scope, protects quality, and works best when time is fixed.",
    result: "stable",
    note: "Good when the team needs something finished with low drama.",
  },
  {
    id: "speed_first",
    label: "speed_first",
    output: "Pushes velocity and visible progress, but can amplify burnout or hidden debt.",
    result: "volatile",
    note: "Useful when the window is tiny and the team can absorb risk.",
  },
  {
    id: "balanced_push",
    label: "balanced_push",
    output: "Balances shipping pressure with survivability and cleaner role boundaries.",
    result: "recommended",
    note: "This is usually the highest-signal branch when both execution and collaboration matter.",
  },
];

const resultColors: Record<string, string> = {
  stable: "text-primary border-primary/30",
  volatile: "text-[#ff7a45] border-[#ff7a45]/30",
  recommended: "text-[#8bffc5] border-[#8bffc5]/30",
};

export function SimulationSection() {
  const ref = useRef<HTMLElement | null>(null);
  const isInView = useInView(ref, { once: true, amount: 0.15 });
  const [visibleChats, setVisibleChats] = useState(0);
  const [showStrategies, setShowStrategies] = useState(false);
  const [showRecommendation, setShowRecommendation] = useState(false);

  useEffect(() => {
    if (!isInView) {
      return;
    }
    const timers: Array<ReturnType<typeof setTimeout>> = [];
    chatSteps.forEach((_, index) => {
      timers.push(setTimeout(() => setVisibleChats(index + 1), 800 + index * 1000));
    });
    timers.push(setTimeout(() => setShowStrategies(true), 5200));
    timers.push(setTimeout(() => setShowRecommendation(true), 7600));
    return () => timers.forEach(clearTimeout);
  }, [isInView]);

  return (
    <section id="simulation" ref={ref} className="relative px-6 py-32">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 16, filter: "blur(4px)" }}
          animate={isInView ? { opacity: 1, y: 0, filter: "blur(0)" } : {}}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
          className="mb-20"
        >
          <p className="mb-3 font-mono text-[11px] uppercase tracking-widest text-primary">Live simulation logic</p>
          <h2 className="max-w-xl text-3xl font-bold leading-tight md:text-4xl">A ranking is not enough if the plan still collapses</h2>
        </motion.div>

        <div className="grid gap-8 lg:grid-cols-2">
          <div className="overflow-hidden rounded border border-border bg-card">
            <div className="flex items-center gap-2 border-b border-border bg-secondary/30 px-4 py-2.5">
              <div className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse-dim" />
              <span className="font-mono text-[10px] uppercase tracking-wider text-text-dim">precog-runtime</span>
            </div>
            <div className="min-h-[320px] space-y-4 p-5">
              <AnimatePresence>
                {chatSteps.slice(0, visibleChats).map((step, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, y: 8, filter: "blur(4px)" }}
                    animate={{ opacity: 1, y: 0, filter: "blur(0)" }}
                    transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                    className="flex gap-3"
                  >
                    <div className="mt-1 flex-shrink-0">
                      <div
                        className={`flex h-6 w-6 items-center justify-center rounded text-[9px] font-semibold ${
                          step.role === "user"
                            ? "bg-secondary text-muted-foreground"
                            : "border border-primary/20 bg-primary/10 text-primary"
                        }`}
                      >
                        {step.role === "user" ? "U" : "PC"}
                      </div>
                    </div>
                    <p className="pt-0.5 text-sm leading-relaxed text-muted-foreground">{step.text}</p>
                  </motion.div>
                ))}
              </AnimatePresence>

              {visibleChats > 0 && visibleChats < chatSteps.length && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-2 pl-9">
                  {[0, 1, 2].map((dot) => (
                    <motion.div
                      key={dot}
                      animate={{ opacity: [0.2, 0.8, 0.2] }}
                      transition={{ duration: 1, repeat: Infinity, delay: dot * 0.2 }}
                      className="h-1 w-1 rounded-full bg-primary"
                    />
                  ))}
                </motion.div>
              )}
            </div>
          </div>

          <div className="space-y-3">
            <AnimatePresence>
              {showStrategies &&
                strategies.map((strategy, index) => (
                  <motion.div
                    key={strategy.id}
                    initial={{ opacity: 0, x: 20, filter: "blur(4px)" }}
                    animate={{ opacity: 1, x: 0, filter: "blur(0)" }}
                    transition={{ duration: 0.5, delay: index * 0.1, ease: [0.16, 1, 0.3, 1] }}
                    className="rounded border border-border bg-card p-4 transition-colors duration-200 hover:border-primary/15"
                  >
                    <div className="mb-2 flex items-center justify-between">
                      <span className="font-mono text-xs font-medium text-text-bright">{strategy.label}</span>
                      <span className={`rounded border px-2 py-0.5 font-mono text-[10px] tracking-wider ${resultColors[strategy.result]}`}>
                        {strategy.result}
                      </span>
                    </div>
                    <p className="mb-2 text-xs text-muted-foreground">{strategy.output}</p>
                    <p className="font-mono text-[10px] text-text-dim">{strategy.note}</p>
                  </motion.div>
                ))}
            </AnimatePresence>

            <AnimatePresence>
              {showRecommendation && (
                <motion.div
                  initial={{ opacity: 0, y: 12, filter: "blur(4px)" }}
                  animate={{ opacity: 1, y: 0, filter: "blur(0)" }}
                  transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                  className="rounded border border-primary/30 bg-primary/5 p-5 glow-border"
                >
                  <div className="mb-3 flex items-center gap-3">
                    <div className="h-2 w-2 rounded-full bg-primary" />
                    <span className="font-mono text-xs font-semibold uppercase tracking-wider text-primary">Recommendation</span>
                  </div>
                  <p className="mb-3 text-sm leading-relaxed text-text-bright">
                    PreCog does not just choose the strongest candidate. It selects the branch that best balances task completion,
                    quality, time, burnout cost, and collaboration survivability.
                  </p>
                  <p className="font-mono text-[11px] leading-relaxed text-text-dim">
                    Output: selected lead, role split, winning strategy, ordered steps, checkpoints, and fallback moves.
                  </p>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </section>
  );
}
