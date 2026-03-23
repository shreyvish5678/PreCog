import type { OrchestrationReport } from "@/types/orchestrator";

import { CollaborationPlanPanel } from "@/components/demo/CollaborationPlanPanel";
import { OutcomeHero } from "@/components/demo/OutcomeHero";
import { PlaybookPanel } from "@/components/demo/PlaybookPanel";

type ResultStepProps = {
  report: OrchestrationReport | null;
  onRestart: () => void;
};

export function ResultStep({ report, onRestart }: ResultStepProps) {
  return (
    <div className="space-y-6">
      <OutcomeHero report={report} />
      <div className="grid gap-6 xl:grid-cols-[0.56fr_0.44fr]">
        <PlaybookPanel playbook={report?.execution_playbook ?? null} />
        <CollaborationPlanPanel items={report?.collaboration_plan ?? []} />
      </div>

      {report && (
        <button
          type="button"
          onClick={onRestart}
          className="rounded-full border border-white/12 px-5 py-3 text-sm font-semibold text-white transition-colors hover:border-white/25 hover:bg-white/6"
        >
          Run another orchestration
        </button>
      )}
    </div>
  );
}
