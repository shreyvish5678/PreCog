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
};

export function WorkflowInputStep(props: WorkflowInputStepProps) {
  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <Badge tone="good">Live backend integration</Badge>
        <h1 className="max-w-4xl text-4xl font-semibold text-white md:text-6xl">
          Use the real orchestrator, but inside the reference demo flow.
        </h1>
        <p className="max-w-3xl text-sm leading-7 text-white/62 md:text-base">
          This step runs the actual backend: it checks the agent stack, compiles local dossiers, ranks candidates for the task,
          branches the selected lead, and returns the final execution playbook.
        </p>
      </div>

      <div className="deck-panel rounded-[32px] p-6 md:p-7">
        <WorkflowControls {...props} />
      </div>
    </div>
  );
}
