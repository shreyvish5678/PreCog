import type { CandidateAnalysis } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";

type CandidateAnalysisGridProps = {
  items: CandidateAnalysis[];
};

export function CandidateAnalysisGrid({ items }: CandidateAnalysisGridProps) {
  return (
    <Panel className="rounded-[28px]">
      <div className="mb-5">
        <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Candidate analysis</div>
        <h3 className="mt-2 text-2xl font-semibold text-white">Deep personal fit readouts</h3>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        {items.length ? (
          items.map((item) => (
            <div key={item.person_id} className="rounded-[24px] border border-white/8 bg-white/5 p-5">
              <div className="flex flex-wrap gap-2">
                <Badge tone="good">{item.display_name}</Badge>
                <Badge>{item.recommended_role}</Badge>
              </div>
              <p className="mt-4 text-sm leading-7 text-white/64">{item.fit_summary}</p>
              <div className="mt-5 grid gap-4 md:grid-cols-2">
                <div>
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/44">Strengths</div>
                  <ul className="mt-3 space-y-2 text-sm leading-6 text-white/62">
                    {item.strengths.map((strength) => (
                      <li key={strength}>• {strength}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/44">Watchouts</div>
                  <ul className="mt-3 space-y-2 text-sm leading-6 text-white/62">
                    {item.watchouts.map((watchout) => (
                      <li key={watchout}>• {watchout}</li>
                    ))}
                  </ul>
                </div>
              </div>
              <div className="mt-5 grid gap-3">
                <div className="rounded-[18px] bg-black/20 px-4 py-3 text-sm leading-6 text-white/62">
                  <span className="font-semibold text-white">Collaboration style:</span> {item.collaboration_style}
                </div>
                <div className="rounded-[18px] bg-black/20 px-4 py-3 text-sm leading-6 text-white/62">
                  <span className="font-semibold text-white">Best use case:</span> {item.best_use_case}
                </div>
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-[22px] border border-dashed border-white/12 px-4 py-8 text-sm leading-7 text-white/48">
            No candidate analysis yet.
          </div>
        )}
      </div>
    </Panel>
  );
}
