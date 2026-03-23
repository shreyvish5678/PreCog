import { Badge } from "@/components/ui/Badge";
import { WorkflowControls } from "@/components/demo/WorkflowControls";
import type { WorkflowPreset } from "@/data/presets";

type WorkflowInputStepProps = {
  task: string;
  rootPath: string;
  relationship: string;
  maxBranches: number;
  maxSteps: number;
  isRunning: boolean;
  onTaskChange: (value: string) => void;
  onRootPathChange: (value: string) => void;
  onRelationshipChange: (value: string) => void;
  onMaxBranchesChange: (value: number) => void;
  onMaxStepsChange: (value: number) => void;
  onRun: () => void;
  onEnsure: () => void;
  presets: WorkflowPreset[];
  phase: "idle" | "preparing" | "compiling" | "ranking" | "branching" | "complete";
};

export function WorkflowInputStep(props: WorkflowInputStepProps) {
  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <Badge tone="good">Private decision engine</Badge>
        <h1 className="max-w-4xl text-4xl font-semibold text-white md:text-6xl">
          Decide who should lead, who should support, and what path is most likely to work.
        </h1>
        <p className="max-w-3xl text-sm leading-7 text-white/62 md:text-base">
          PreCog reads your local people context, recommends who should own the work, explores several futures, and returns the
          clearest execution plan without dumping internal logs or technical noise into the experience.
        </p>
      </div>

      <div className="deck-panel rounded-[32px] p-6 md:p-7">
        <WorkflowControls {...props} />
      </div>
    </div>
  );
}
