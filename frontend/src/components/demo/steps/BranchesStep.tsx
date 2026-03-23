import type { OrchestrationReport } from "@/types/orchestrator";

import { BranchExplorer } from "@/components/demo/BranchExplorer";
import { OutcomeHero } from "@/components/demo/OutcomeHero";

type BranchesStepProps = {
  report: OrchestrationReport | null;
  isRunning: boolean;
  phase: "idle" | "preparing" | "compiling" | "ranking" | "branching" | "complete";
  maxBranches: number;
  maxSteps: number;
  onNext: () => void;
};

export function BranchesStep({ report, isRunning, phase, maxBranches, maxSteps, onNext }: BranchesStepProps) {
  return (
    <div className="space-y-6">
      <OutcomeHero report={report} />
      <BranchExplorer
        items={report?.branch_results ?? []}
        isRunning={isRunning && phase === "branching"}
        maxBranches={maxBranches}
        maxSteps={maxSteps}
      />
      {report && (
        <button
          type="button"
          onClick={onNext}
          className="rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-5 py-3 text-sm font-semibold text-slate-950 transition-transform hover:-translate-y-0.5"
        >
          Continue to final playbook
        </button>
      )}
    </div>
  );
}
