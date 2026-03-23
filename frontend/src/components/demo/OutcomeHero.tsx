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
          Future search is about to begin. As soon as the simulation finishes, this screen will show the winning owner, support
          structure, and the clearest path forward.
        </div>
      </Panel>
    );
  }

  const lead = report.ranking.find((item) => item.person_id === report.selected_person_id);
  const supportNames = report.collaboration_plan
    .slice(1, 3)
    .map((item) => item.display_name)
    .filter(Boolean);

  return (
    <Panel className="rounded-[30px] overflow-hidden">
      <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Badge tone="good">{lead?.display_name ?? report.selected_person_id}</Badge>
            <Badge>{report.selected_strategy.replaceAll("_", " ")}</Badge>
            <Badge>{report.branch_results.length} branch{report.branch_results.length === 1 ? "" : "es"} explored</Badge>
          </div>
          <div className="space-y-3">
            <h2 className="text-3xl font-semibold text-white">The current best lead is {lead?.display_name ?? report.selected_person_id}.</h2>
            <p className="max-w-3xl text-sm leading-7 text-white/64">{report.execution_playbook.summary}</p>
          </div>
        </div>

        <div className="grid gap-3">
          <div className="rounded-[20px] border border-white/8 bg-white/5 p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-white/42">Recommendation strength</div>
            <div className="mt-2 text-3xl font-semibold text-white">{Math.round((lead?.total_score ?? 0) * 100)}%</div>
            <p className="mt-2 text-sm leading-6 text-white/58">
              Best overall fit once execution speed, collaboration risk, and pressure behavior are weighted together.
            </p>
          </div>
          <div className="rounded-[20px] border border-white/8 bg-white/5 p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-white/42">Suggested support</div>
            <p className="mt-2 text-sm leading-6 text-white/56">
              {supportNames.length
                ? `Keep ${supportNames.join(" and ")} close to the lead for translation, follow-through, or scope control.`
                : "No supporting lineup was needed for this run."}
            </p>
          </div>
        </div>
      </div>
    </Panel>
  );
}
