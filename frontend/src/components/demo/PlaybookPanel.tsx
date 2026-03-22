import type { ExecutionPlaybook } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";

type PlaybookPanelProps = {
  playbook: ExecutionPlaybook | null;
};

export function PlaybookPanel({ playbook }: PlaybookPanelProps) {
  return (
    <Panel className="rounded-[28px]">
      <div className="mb-5">
        <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Execution playbook</div>
        <h3 className="mt-2 text-2xl font-semibold text-white">Reverse-engineered winning path</h3>
      </div>

      {playbook ? (
        <div className="space-y-5">
          <div className="flex flex-wrap gap-2">
            <Badge tone="good">{playbook.person_id}</Badge>
            <Badge>{playbook.strategy_name}</Badge>
          </div>
          <p className="text-sm leading-7 text-white/64">{playbook.summary}</p>

          <div className="grid gap-4 lg:grid-cols-2">
            <ListSection title="Ordered steps" items={playbook.ordered_steps} />
            <ListSection title="Checkpoints" items={playbook.checkpoints} />
            <ListSection title="Risks" items={playbook.risks} />
            <ListSection title="Fallback moves" items={playbook.fallback_moves} />
          </div>

          <ListSection title="Expected deliverables" items={playbook.expected_deliverables} />
        </div>
      ) : (
        <div className="rounded-[22px] border border-dashed border-white/12 px-4 py-8 text-sm leading-7 text-white/48">
          No playbook yet.
        </div>
      )}
    </Panel>
  );
}

function ListSection({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="rounded-[22px] border border-white/8 bg-white/5 p-5">
      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">{title}</div>
      <ul className="mt-4 space-y-2 text-sm leading-7 text-white/62">
        {items.length ? items.map((item) => <li key={item}>• {item}</li>) : <li>None</li>}
      </ul>
    </div>
  );
}
