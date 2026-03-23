import type { SandboxBranchResult } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";
type BranchExplorerProps = {
  items: SandboxBranchResult[];
  isRunning?: boolean;
  maxBranches?: number;
  maxSteps?: number;
};

export function BranchExplorer({ items, isRunning = false, maxBranches = 0, maxSteps = 0 }: BranchExplorerProps) {
  return (
    <Panel className="rounded-[30px]">
      <div className="mb-6">
        <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Branch explorer</div>
        <h3 className="mt-2 text-2xl font-semibold text-white">Deep future traces, branch outcomes, and execution drift</h3>
      </div>

      <div className="space-y-6">
        {items.length ? (
          items.map((branch) => (
            <div key={branch.branch_id} className="rounded-[28px] border border-white/8 bg-white/5 p-5">
              <div className="flex flex-wrap gap-2">
                <Badge tone="good">{branch.strategy_name}</Badge>
                <Badge>{Math.round(branch.final_state.completion_likelihood * 100)}% completion likelihood</Badge>
                <Badge>score {branch.score.toFixed(2)}</Badge>
              </div>

              <p className="mt-4 text-sm leading-7 text-white/64">{branch.summary}</p>

              <div className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
                <MetricCard label="Progress" value={`${Math.round(branch.final_state.progress * 100)}%`} />
                <MetricCard label="Quality" value={`${Math.round(branch.final_state.quality * 100)}%`} />
                <MetricCard label="Time used" value={`${branch.final_state.elapsed_hours.toFixed(1)}h`} />
                <MetricCard label="Artifacts" value={`${branch.final_state.produced_artifacts.length}`} />
              </div>

              <div className="mt-5 space-y-4">
                {branch.steps.map((step) => (
                  <div key={`${branch.branch_id}-${step.step_index}`} className="rounded-[22px] border border-white/8 bg-black/20 p-5">
                    <div className="flex flex-wrap gap-2">
                      <Badge tone="good">step {step.step_index}</Badge>
                      <Badge>{step.attempted_action.action_family.replaceAll("_", " ")}</Badge>
                      <Badge
                        tone={
                          step.environment_response.status === "success"
                            ? "good"
                            : step.environment_response.status === "partial"
                              ? "warn"
                              : "bad"
                        }
                      >
                        {step.environment_response.status}
                      </Badge>
                    </div>
                    <h4 className="mt-4 text-lg font-semibold text-white">{step.attempted_action.objective}</h4>
                    <p className="mt-2 text-sm leading-7 text-white/62">{step.attempted_action.rationale}</p>

                    <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
                      <MetricCard label="Outcome" value={step.environment_response.status} />
                      <MetricCard label="Time" value={`${step.environment_response.time_cost_hours.toFixed(1)}h`} />
                      <MetricCard label="Progress gained" value={`${Math.round(step.environment_response.progress_delta * 100)}%`} />
                      <MetricCard label="Burnout pressure" value={formatSignedPercent(step.environment_response.burnout_effect)} />
                    </div>

                    <div className="mt-4 rounded-[18px] border border-white/8 bg-white/5 p-4">
                      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">What happened</div>
                      <p className="mt-3 text-sm leading-7 text-white/60">{step.environment_response.explanation}</p>
                    </div>

                    <div className="mt-4 grid gap-4 lg:grid-cols-2">
                      <ListCard title="Behavior notes" items={step.branch_notes} />
                      <ListCard title="Artifacts touched" items={step.artifact_delta} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))
        ) : isRunning ? (
          <div className="grid gap-4 lg:grid-cols-2">
            {Array.from({ length: Math.max(1, maxBranches) }).map((_, branchIndex) => (
              <div key={`placeholder-${branchIndex}`} className="rounded-[24px] border border-white/8 bg-white/5 p-5">
                <div className="flex flex-wrap gap-2">
                  <Badge tone="warn">branch {branchIndex + 1}</Badge>
                  <Badge>simulating</Badge>
                </div>
                <p className="mt-4 text-sm leading-7 text-white/58">
                  Exploring a distinct path for ownership, collaboration, and failure recovery.
                </p>
                <div className="mt-4 grid gap-3">
                  {Array.from({ length: Math.max(1, Math.min(maxSteps, 4)) }).map((__, stepIndex) => (
                    <div key={`placeholder-${branchIndex}-${stepIndex}`} className="rounded-[18px] border border-white/8 bg-black/20 p-4">
                      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">
                        Step {stepIndex + 1}
                      </div>
                      <div className="mt-3 h-2 rounded-full bg-white/8">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b]"
                          style={{ width: `${Math.max(20, 90 - stepIndex * 18)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="rounded-[22px] border border-dashed border-white/12 px-4 py-8 text-sm leading-7 text-white/48">
            No branch results yet.
          </div>
        )}
      </div>
    </Panel>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-[18px] border border-white/8 bg-white/5 p-4">
      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">{label}</div>
      <div className="mt-3 text-lg font-semibold text-white">{value}</div>
    </div>
  );
}

function ListCard({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="rounded-[18px] border border-white/8 bg-white/5 p-4">
      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">{title}</div>
      <ul className="mt-3 space-y-2 text-sm leading-6 text-white/60">
        {items.length ? items.map((item) => <li key={item}>• {item}</li>) : <li>None</li>}
      </ul>
    </div>
  );
}

function formatSignedPercent(value: number) {
  const pct = Math.round(value * 100);
  return `${pct > 0 ? "+" : ""}${pct}%`;
}
