import { WandSparkles } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import type { WorkflowPreset } from "@/data/presets";
import { cn } from "@/lib/cn";

type WorkflowControlsProps = {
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

export function WorkflowControls({
  task,
  rootPath,
  relationship,
  maxBranches,
  maxSteps,
  isRunning,
  onTaskChange,
  onRootPathChange,
  onRelationshipChange,
  onMaxBranchesChange,
  onMaxStepsChange,
  onRun,
  onEnsure,
  presets,
}: WorkflowControlsProps) {
  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap gap-2">
        {presets.map((preset) => (
          <button
            key={preset.label}
            type="button"
            onClick={() => {
              onTaskChange(preset.value);
              onMaxBranchesChange(preset.maxBranches);
              onMaxStepsChange(preset.maxSteps);
            }}
            className={cn(
              "rounded-full border px-4 py-2 text-xs font-semibold uppercase tracking-[0.18em] transition-colors",
              task === preset.value
                ? "border-[#8bffc5]/30 bg-[#8bffc5]/12 text-[#dfffee]"
                : "border-white/10 bg-white/5 text-white/62 hover:text-white",
            )}
          >
            {preset.label}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-3 text-[11px] uppercase tracking-[0.22em] text-white/42">
        <span>Selected depth</span>
        <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-white/62">
          {maxBranches} branch{maxBranches === 1 ? "" : "es"}
        </span>
        <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-white/62">
          {maxSteps} step{maxSteps === 1 ? "" : "s"}
        </span>
        <span className="text-white/38">
          {presets.find((preset) => preset.value === task)?.note ?? "Custom live workflow profile."}
        </span>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.3fr_0.7fr]">
        <label className="grid gap-2 text-sm text-white/74">
          Task prompt
          <textarea
            value={task}
            onChange={(event) => onTaskChange(event.target.value)}
            className="min-h-[180px] rounded-[24px] border border-white/10 bg-white/5 px-5 py-4 text-sm leading-7 text-white outline-none ring-0 transition-colors focus:border-[#8bffc5]/35"
          />
        </label>

        <div className="grid gap-4">
          <label className="grid gap-2 text-sm text-white/74">
            Root path
            <input
              value={rootPath}
              onChange={(event) => onRootPathChange(event.target.value)}
              className="rounded-[20px] border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition-colors focus:border-[#8bffc5]/35"
            />
          </label>

          <label className="grid gap-2 text-sm text-white/74">
            Relationship
            <select
              value={relationship}
              onChange={(event) => onRelationshipChange(event.target.value)}
              className="rounded-[20px] border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition-colors focus:border-[#8bffc5]/35"
            >
              <option value="peer">peer</option>
              <option value="close_friend">close_friend</option>
              <option value="mentor">mentor</option>
              <option value="critic">critic</option>
            </select>
          </label>

          <div className="grid grid-cols-2 gap-4">
            <label className="grid gap-2 text-sm text-white/74">
              Branches
              <input
                type="number"
                min={1}
                max={6}
                value={maxBranches}
                onChange={(event) => onMaxBranchesChange(Number(event.target.value) || 1)}
                className="rounded-[20px] border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition-colors focus:border-[#8bffc5]/35"
              />
            </label>
            <label className="grid gap-2 text-sm text-white/74">
              Steps
              <input
                type="number"
                min={1}
                max={8}
                value={maxSteps}
                onChange={(event) => onMaxStepsChange(Number(event.target.value) || 1)}
                className="rounded-[20px] border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition-colors focus:border-[#8bffc5]/35"
              />
            </label>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="button"
              onClick={onRun}
              disabled={isRunning}
              className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-5 py-3 text-sm font-semibold text-slate-950 transition-transform hover:-translate-y-0.5 disabled:cursor-wait disabled:opacity-60"
            >
              <WandSparkles className="h-4 w-4" />
              {isRunning ? "Running workflow" : "Run full workflow"}
            </button>
            <button
              type="button"
              onClick={onEnsure}
              disabled={isRunning}
              className="rounded-full border border-white/12 px-5 py-3 text-sm font-semibold text-white/72 transition-colors hover:border-white/22 hover:bg-white/6 hover:text-white disabled:cursor-wait disabled:opacity-60"
            >
              Ensure stack
            </button>
            <Badge tone="good">Hermes-first planning</Badge>
          </div>
        </div>
      </div>
    </div>
  );
}
