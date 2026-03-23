import type { BackendStatus, DossierCompileResponse } from "@/types/orchestrator";

import { StatusRail } from "@/components/demo/StatusRail";
import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";

type CompileStepProps = {
  isRunning: boolean;
  timeline: Array<{ title: string; detail: string; tone: "good" | "warn" | "bad" }>;
  backends: BackendStatus[] | null;
  compiled: DossierCompileResponse | null;
  error: string | null;
  onNext: () => void;
};

export function CompileStep({ isRunning, timeline, backends, compiled, error, onNext }: CompileStepProps) {
  return (
    <div className="grid gap-6 xl:grid-cols-[0.36fr_0.64fr]">
      <StatusRail isRunning={isRunning} timeline={timeline} backends={backends} error={error} />

      <Panel className="rounded-[28px]">
        <div className="mb-5">
          <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Profiles ready</div>
          <h3 className="mt-2 text-2xl font-semibold text-white">Your people context has been turned into live profiles</h3>
        </div>

        {compiled ? (
          <div className="space-y-5">
            <div className="flex flex-wrap gap-2">
              <Badge tone="good">{compiled.root_path}</Badge>
              <Badge>{compiled.compiled_person_ids.length} people loaded</Badge>
            </div>

            <div className="rounded-[22px] border border-white/8 bg-white/5 p-5">
              <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">What was prepared</div>
              <p className="mt-3 text-sm leading-7 text-white/60">
                Each person now has a compiled identity, memory, current state, collaboration profile, and execution posture ready
                for ranking and scenario search.
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                {compiled.compiled_person_ids.map((person) => (
                  <Badge key={person}>{person}</Badge>
                ))}
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              {Object.entries(compiled.bootstrap_files).map(([person, files]) => (
                <div key={person} className="rounded-[22px] border border-white/8 bg-white/5 p-5">
                  <div className="mb-3 flex flex-wrap gap-2">
                    <Badge tone="good">{person}</Badge>
                    <Badge>{files.length} layers ready</Badge>
                  </div>
                  <p className="text-sm leading-7 text-white/60">
                    Identity, memory, current state, first-person operating context, and sandbox instructions are ready for this
                    person.
                  </p>
                </div>
              ))}
            </div>

            <button
              type="button"
              onClick={onNext}
              className="rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-5 py-3 text-sm font-semibold text-slate-950 transition-transform hover:-translate-y-0.5"
            >
              Continue to ranking
            </button>
          </div>
        ) : (
          <div className="rounded-[22px] border border-dashed border-white/12 px-4 py-8 text-sm leading-7 text-white/48">
            Run the workflow to populate compile results.
          </div>
        )}
      </Panel>
    </div>
  );
}
