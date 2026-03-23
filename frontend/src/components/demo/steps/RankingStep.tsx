import type { TaskFitResponse } from "@/types/orchestrator";

import { RankingTable } from "@/components/demo/RankingTable";

type RankingStepProps = {
  ranking: TaskFitResponse | null;
  onNext: () => void;
};

export function RankingStep({ ranking, onNext }: RankingStepProps) {
  return (
    <div className="space-y-6">
      <RankingTable ranking={ranking} />
      {ranking && (
        <button
          type="button"
          onClick={onNext}
          className="rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-5 py-3 text-sm font-semibold text-slate-950 transition-transform hover:-translate-y-0.5"
        >
          Continue to personal analysis
        </button>
      )}
    </div>
  );
}
