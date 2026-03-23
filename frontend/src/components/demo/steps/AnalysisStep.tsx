import type { CollaborationRecommendation, CandidateAnalysis } from "@/types/orchestrator";

import { CandidateAnalysisGrid } from "@/components/demo/CandidateAnalysisGrid";
import { CollaborationPlanPanel } from "@/components/demo/CollaborationPlanPanel";

type AnalysisStepProps = {
  analyses: CandidateAnalysis[];
  collaborationPlan: CollaborationRecommendation[];
  onNext: () => void;
};

export function AnalysisStep({ analyses, collaborationPlan, onNext }: AnalysisStepProps) {
  return (
    <div className="space-y-6">
      <div className="grid gap-6 xl:grid-cols-[0.6fr_0.4fr]">
        <CandidateAnalysisGrid items={analyses} />
        <CollaborationPlanPanel items={collaborationPlan} />
      </div>
      {(analyses.length > 0 || collaborationPlan.length > 0) && (
        <button
          type="button"
          onClick={onNext}
          className="rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-5 py-3 text-sm font-semibold text-slate-950 transition-transform hover:-translate-y-0.5"
        >
          Continue to future search
        </button>
      )}
    </div>
  );
}
