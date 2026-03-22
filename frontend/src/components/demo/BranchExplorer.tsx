import type { SandboxBranchResult } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";
import { prettyJson } from "@/lib/format";

type BranchExplorerProps = {
  items: SandboxBranchResult[];
};

export function BranchExplorer({ items }: BranchExplorerProps) {
  return (
    <Panel className="rounded-[30px]">
      <div className="mb-6">
        <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Branch explorer</div>
        <h3 className="mt-2 text-2xl font-semibold text-white">Deep branch traces, notes, and state drift</h3>
      </div>

      <div className="space-y-6">
        {items.length ? (
          items.map((branch) => (
            <div key={branch.branch_id} className="rounded-[28px] border border-white/8 bg-white/5 p-5">
              <div className="flex flex-wrap gap-2">
                <Badge tone="good">{branch.strategy_name}</Badge>
                <Badge>score {branch.score.toFixed(3)}</Badge>
                <Badge>trace {branch.backend_trace.join(" → ")}</Badge>
              </div>

              <p className="mt-4 text-sm leading-7 text-white/64">{branch.summary}</p>

              <div className="mt-5 grid gap-4 xl:grid-cols-2">
                <JsonCard title="Final state" payload={branch.final_state} />
                <JsonCard title="Hidden state" payload={branch.final_hidden_state} />
              </div>

              <div className="mt-5 space-y-4">
                {branch.steps.map((step) => (
                  <div key={`${branch.branch_id}-${step.step_index}`} className="rounded-[22px] border border-white/8 bg-black/20 p-5">
                    <div className="flex flex-wrap gap-2">
                      <Badge tone="good">step {step.step_index}</Badge>
                      <Badge>{step.attempted_action.action_family}</Badge>
                      <Badge>{step.execution_backend}</Badge>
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

                    <div className="mt-4 grid gap-4 lg:grid-cols-2">
                      <ListCard title="Backend notes" items={step.backend_notes} />
                      <ListCard title="Branch notes" items={step.branch_notes} />
                      <ListCard title="Artifact delta" items={step.artifact_delta} />
                      <div className="rounded-[18px] border border-white/8 bg-white/5 p-4">
                        <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">Snapshot</div>
                        <div className="mt-3 break-all text-sm leading-7 text-white/58">{step.workspace_snapshot_ref}</div>
                      </div>
                    </div>

                    <div className="mt-4 grid gap-4 xl:grid-cols-2">
                      <JsonCard title="State delta" payload={step.state_delta} compact />
                      <JsonCard title="Environment response" payload={step.environment_response} compact />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-[22px] border border-dashed border-white/12 px-4 py-8 text-sm leading-7 text-white/48">
            No branch results yet.
          </div>
        )}
      </div>
    </Panel>
  );
}

function JsonCard({ title, payload, compact = false }: { title: string; payload: unknown; compact?: boolean }) {
  return (
    <div className="rounded-[18px] border border-white/8 bg-white/5 p-4">
      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">{title}</div>
      <pre className={compact ? "mt-3 max-h-64 overflow-auto rounded-[16px] bg-black/30 p-4 text-xs text-white/74" : "mt-3 overflow-auto rounded-[16px] bg-black/30 p-4 text-xs text-white/74"}>
        {prettyJson(payload)}
      </pre>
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
