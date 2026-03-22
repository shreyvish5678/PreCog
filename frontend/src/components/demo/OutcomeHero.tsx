import type { OrchestrationReport } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";

type OutcomeHeroProps = {
  report: OrchestrationReport | null;
};

export function OutcomeHero({ report }: OutcomeHeroProps) {
  if (!report) {
    return (
      <Panel className="rounded-[28px]">
        <div className="rounded-[22px] border border-dashed border-white/12 px-5 py-8 text-sm leading-7 text-white/48">
          No orchestration report yet. Run the workflow to populate the ranking, role split, playbook, and branch explorer.
        </div>
      </Panel>
    );
  }

  const lead = report.ranking.find((item) => item.person_id === report.selected_person_id);

  return (
    <Panel className="rounded-[30px] overflow-hidden">
      <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Badge tone="good">{lead?.display_name ?? report.selected_person_id}</Badge>
            <Badge>{report.selected_strategy}</Badge>
            <Badge>orch {report.orchestration_id}</Badge>
          </div>
          <div className="space-y-3">
            <h2 className="text-3xl font-semibold text-white">The current best lead is {lead?.display_name ?? report.selected_person_id}.</h2>
            <p className="max-w-3xl text-sm leading-7 text-white/64">{report.execution_playbook.summary}</p>
          </div>
        </div>

        <div className="grid gap-3">
          <div className="rounded-[20px] border border-white/8 bg-white/5 p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-white/42">Available backends</div>
            <div className="mt-2 flex flex-wrap gap-2">
              {report.available_backends.map((backend) => (
                <Badge key={backend} tone={backend === "hermes" ? "good" : "default"}>
                  {backend}
                </Badge>
              ))}
            </div>
          </div>
          <div className="rounded-[20px] border border-white/8 bg-white/5 p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-white/42">Fallback notes</div>
            <div className="mt-2 space-y-2 text-sm leading-6 text-white/56">
              {report.backend_fallback_notes.length ? (
                report.backend_fallback_notes.map((note) => <p key={note}>{note}</p>)
              ) : (
                <p>No fallbacks were needed for this run.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </Panel>
  );
}
