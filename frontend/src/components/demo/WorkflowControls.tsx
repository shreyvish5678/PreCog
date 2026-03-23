import { WandSparkles } from "lucide-react";
import { useState } from "react";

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
  phase?: "idle" | "preparing" | "compiling" | "ranking" | "branching" | "complete";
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
  phase = "idle",
}: WorkflowControlsProps) {
  const [showAdvanced, setShowAdvanced] = useState(false);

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
        <span>Exploration depth</span>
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

      <div className="grid gap-4 xl:grid-cols-[1.45fr_0.55fr]">
        <label className="grid gap-2 text-sm text-white/74">
          What decision are you trying to make?
          <textarea
            value={task}
            onChange={(event) => onTaskChange(event.target.value)}
            className="min-h-[180px] rounded-[24px] border border-white/10 bg-white/5 px-5 py-4 text-sm leading-7 text-white outline-none ring-0 transition-colors focus:border-[#8bffc5]/35"
          />
        </label>

        <div className="grid gap-4">
          <div className="grid grid-cols-2 gap-4 rounded-[24px] border border-white/8 bg-black/20 p-5">
            <label className="grid gap-2 text-sm text-white/74">
              Branches to explore
              <input
                type="number"
                min={1}
                max={12}
                value={maxBranches}
                onChange={(event) => onMaxBranchesChange(Math.min(12, Math.max(1, Number(event.target.value) || 1)))}
                className="rounded-[20px] border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition-colors focus:border-[#8bffc5]/35"
              />
            </label>
            <label className="grid gap-2 text-sm text-white/74">
              Steps per branch
              <input
                type="number"
                min={1}
                max={12}
                value={maxSteps}
                onChange={(event) => onMaxStepsChange(Math.min(12, Math.max(1, Number(event.target.value) || 1)))}
                className="rounded-[20px] border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition-colors focus:border-[#8bffc5]/35"
              />
            </label>
          </div>

          <div className="rounded-[24px] border border-white/8 bg-white/5 p-5">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-white/42">What happens next</div>
            <ul className="mt-4 space-y-3 text-sm leading-7 text-white/62">
              <li>• Load the local profiles from your `persons/` directory.</li>
              <li>• Rank who should lead, support, or stay tightly scoped.</li>
              <li>• Explore several execution paths and return the clearest playbook.</li>
            </ul>
          </div>

          <button
            type="button"
            onClick={() => setShowAdvanced((value) => !value)}
            className="rounded-full border border-white/12 px-4 py-2 text-xs font-semibold uppercase tracking-[0.18em] text-white/62 transition-colors hover:border-white/24 hover:text-white"
          >
            {showAdvanced ? "Hide advanced settings" : "Show advanced settings"}
          </button>

          {showAdvanced && (
            <div className="grid gap-4 rounded-[24px] border border-white/8 bg-black/20 p-5">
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

              <div className="rounded-[20px] border border-white/8 bg-white/[0.03] px-4 py-3 text-sm leading-6 text-white/58">
                Branch count and step depth are controlled above so they stay visible during setup.
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="button"
              onClick={onRun}
              disabled={isRunning}
              className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-5 py-3 text-sm font-semibold text-slate-950 transition-transform hover:-translate-y-0.5 disabled:cursor-wait disabled:opacity-60"
            >
              <WandSparkles className="h-4 w-4" />
              {isRunning ? "Building recommendation" : "Analyze scenario"}
            </button>
            <button
              type="button"
              onClick={onEnsure}
              disabled={isRunning}
              className="rounded-full border border-white/12 px-5 py-3 text-sm font-semibold text-white/72 transition-colors hover:border-white/22 hover:bg-white/6 hover:text-white disabled:cursor-wait disabled:opacity-60"
            >
              Prepare AI stack
            </button>
            <Badge tone={phase === "complete" ? "good" : phase === "idle" ? "default" : "warn"}>
              {phase === "complete" ? "Recommendation ready" : phase === "idle" ? "Private local workspace" : "Recommendation in progress"}
            </Badge>
          </div>
        </div>
      </div>
    </div>
  );
}
