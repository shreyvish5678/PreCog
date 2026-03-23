import { motion, useInView } from "framer-motion";
import { useRef } from "react";

export function FooterSection() {
  const ref = useRef<HTMLElement | null>(null);
  const isInView = useInView(ref, { once: true, amount: 0.3 });

  return (
    <footer ref={ref} className="relative border-t border-border px-6 py-24">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
          className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center"
        >
          <div>
            <div className="mb-2 flex items-center gap-2">
              <div className="h-2 w-2 rounded-full bg-primary animate-pulse-dim" />
              <span className="font-mono text-sm font-semibold uppercase tracking-widest text-text-bright">PreCog</span>
            </div>
            <p className="max-w-md font-mono text-[11px] text-text-dim">
              Full-stack replica orchestration. Dossier-native ranking. Sandbox branch simulation. Optional RocketRide on the chat-log path.
            </p>
          </div>

          <div className="text-right font-mono text-[10px] tracking-wider text-text-dim">
            <p>Frontend + backend integrated</p>
            <p className="mt-1">Public repo ships code only, not local people data</p>
          </div>
        </motion.div>
      </div>
    </footer>
  );
}
