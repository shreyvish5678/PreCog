import type { OrchestrationReport } from "@/types/orchestrator";

import { PlaybookPanel } from "@/components/demo/PlaybookPanel";
import { RawArtifactsPanel } from "@/components/demo/RawArtifactsPanel";

type ResultStepProps = {
  report: OrchestrationReport | null;
  payload: unknown;
  onRestart: () => void;
};

export function ResultStep({ report, payload, onRestart }: ResultStepProps) {
  return (
    <div className="space-y-6">
      <div className="grid gap-6 xl:grid-cols-[0.56fr_0.44fr]">
        <PlaybookPanel playbook={report?.execution_playbook ?? null} />
        <RawArtifactsPanel payload={payload} />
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
