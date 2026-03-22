import type { CollaborationRecommendation } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";

type CollaborationPlanPanelProps = {
  items: CollaborationRecommendation[];
};

export function CollaborationPlanPanel({ items }: CollaborationPlanPanelProps) {
  return (
    <Panel className="rounded-[28px]">
      <div className="mb-5">
        <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Collaboration plan</div>
        <h3 className="mt-2 text-2xl font-semibold text-white">Role split and handoff boundaries</h3>
      </div>

      <div className="space-y-4">
        {items.length ? (
          items.map((item, index) => (
            <div key={`${item.person_id}-${item.role}`} className="rounded-[24px] border border-white/8 bg-white/5 p-5">
              <div className="flex flex-wrap gap-2">
                <Badge tone={index === 0 ? "good" : "default"}>{item.display_name}</Badge>
                <Badge>{item.role}</Badge>
              </div>
              <div className="mt-4 space-y-3 text-sm leading-7 text-white/62">
                <p>
                  <span className="font-semibold text-white">Why:</span> {item.why}
                </p>
                <p>
                  <span className="font-semibold text-white">Handoff:</span> {item.handoff}
                </p>
                <p>
                  <span className="font-semibold text-white">Coordination risk:</span> {item.coordination_risk}
                </p>
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-[22px] border border-dashed border-white/12 px-4 py-8 text-sm leading-7 text-white/48">
            No collaboration plan yet.
          </div>
        )}
      </div>
    </Panel>
  );
}
