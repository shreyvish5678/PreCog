import type { TaskFitResponse } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Meter } from "@/components/ui/Meter";
import { Panel } from "@/components/ui/Panel";

type RankingTableProps = {
  ranking: TaskFitResponse | null;
};

export function RankingTable({ ranking }: RankingTableProps) {
  return (
    <Panel className="rounded-[28px]">
      <div className="mb-5 flex items-end justify-between gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Ranking</div>
          <h3 className="mt-2 text-2xl font-semibold text-white">Full candidate fit table</h3>
        </div>
        {ranking?.selected_person_id && <Badge tone="good">winner {ranking.selected_person_id}</Badge>}
      </div>

      <div className="space-y-4">
        {ranking?.rankings.length ? (
          ranking.rankings.map((candidate, index) => (
            <div key={candidate.person_id} className="rounded-[24px] border border-white/8 bg-white/5 p-5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="space-y-2">
                  <div className="flex flex-wrap gap-2">
                    <Badge tone={index === 0 ? "good" : "default"}>#{index + 1}</Badge>
                    <Badge>{candidate.display_name}</Badge>
                  </div>
                  <div className="text-sm leading-7 text-white/62">{candidate.rationale}</div>
                  <div className="text-sm text-white/46">Failure mode: {candidate.likely_failure_mode}</div>
                </div>

                <div className="grid min-w-[280px] flex-1 gap-3">
                  <Meter label="total" value={candidate.total_score} />
                  <div className="grid gap-3 md:grid-cols-2">
                    <Meter label="technical" value={candidate.technical_fit} />
                    <Meter label="outreach" value={candidate.communication_outreach_fit} />
                    <Meter label="collaboration" value={candidate.collaboration_fit} />
                    <Meter label="urgency" value={candidate.urgency_fit} />
                  </div>
                </div>
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-[22px] border border-dashed border-white/12 px-4 py-8 text-sm leading-7 text-white/48">
            No ranking data yet.
          </div>
        )}
      </div>
    </Panel>
  );
}
