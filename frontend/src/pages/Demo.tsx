import Navbar from "@/components/Navbar";
import { AnalysisStep } from "@/components/demo/steps/AnalysisStep";
import { BranchesStep } from "@/components/demo/steps/BranchesStep";
import { CompileStep } from "@/components/demo/steps/CompileStep";
import { RankingStep } from "@/components/demo/steps/RankingStep";
import { ResultStep } from "@/components/demo/steps/ResultStep";
import { WorkflowInputStep } from "@/components/demo/steps/WorkflowInputStep";
import { workflowPresets } from "@/data/presets";
import { useWorkflow } from "@/hooks/useWorkflow";
import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";

type DemoStep = "input" | "compile" | "rank" | "analysis" | "branches" | "result";

const stepLabels: Array<{ id: DemoStep; label: string }> = [
  { id: "input", label: "Scenario" },
  { id: "compile", label: "Profiles" },
  { id: "rank", label: "Ranking" },
  { id: "analysis", label: "Team Plan" },
  { id: "branches", label: "Futures" },
  { id: "result", label: "Playbook" },
];

const defaultPreset = workflowPresets[0];
const stepOrder: Record<DemoStep, number> = {
  input: 0,
  compile: 1,
  rank: 2,
  analysis: 3,
  branches: 4,
  result: 5,
};

export default function DemoPage() {
  const workflow = useWorkflow();
  const [step, setStep] = useState<DemoStep>("input");
  const [task, setTask] = useState(defaultPreset.value);
  const [rootPath, setRootPath] = useState("persons");
  const [relationship, setRelationship] = useState("peer");
  const [maxBranches, setMaxBranches] = useState(defaultPreset.maxBranches);
  const [maxSteps, setMaxSteps] = useState(defaultPreset.maxSteps);

  const unlockedSteps = new Set<DemoStep>(["input"]);
  if (workflow.compiled) {
    unlockedSteps.add("compile");
  }
  if (workflow.ranking) {
    unlockedSteps.add("rank");
  }
  if (workflow.orchestration?.candidate_analyses?.length || workflow.orchestration?.collaboration_plan?.length) {
    unlockedSteps.add("analysis");
  }
  if (workflow.orchestration?.branch_results?.length) {
    unlockedSteps.add("branches");
  }
  if (workflow.orchestration?.execution_playbook) {
    unlockedSteps.add("result");
  }

  const latestStep: DemoStep =
    workflow.phase === "branching"
      ? "branches"
      : workflow.phase === "ranking"
        ? "rank"
        : workflow.phase === "compiling"
          ? "compile"
          : workflow.orchestration?.execution_playbook
            ? "result"
            : workflow.orchestration?.branch_results?.length
              ? "branches"
              : workflow.orchestration?.candidate_analyses?.length || workflow.orchestration?.collaboration_plan?.length
                ? "analysis"
                : workflow.ranking
                  ? "rank"
                  : workflow.compiled
                    ? "compile"
                    : "input";

  useEffect(() => {
    if (stepOrder[latestStep] > stepOrder[step]) {
      setStep(latestStep);
    }
  }, [latestStep, step]);

  const currentIndex = stepLabels.findIndex((item) => item.id === step);

  function runWorkflow() {
    void workflow.runWorkflow({ task, rootPath, relationship, maxBranches, maxSteps });
  }

  function restartWorkflow() {
    setStep("input");
  }

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      <div className="pt-14">
        <div className="border-b border-border bg-card/50">
          <div className="mx-auto flex max-w-5xl items-center gap-2 overflow-x-auto px-6 py-4">
            {stepLabels.map((item, index) => (
              <div key={item.id} className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => unlockedSteps.has(item.id) && setStep(item.id)}
                  className={`rounded px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider transition-all duration-200 ${
                    item.id === step
                      ? "border border-primary/30 bg-primary/10 text-primary"
                      : unlockedSteps.has(item.id)
                        ? "cursor-pointer text-text-dim hover:text-primary"
                        : "cursor-default text-text-dim/40"
                  }`}
                >
                  {item.label}
                </button>
                {index < stepLabels.length - 1 && (
                  <div className={`h-px w-6 ${index < currentIndex ? "bg-primary/40" : "bg-border"}`} />
                )}
              </div>
            ))}
          </div>
        </div>

        <main className="px-6 py-12">
          <div className="mx-auto max-w-7xl">
            <AnimatePresence mode="wait">
              <motion.div
                key={step}
                initial={{ opacity: 0, y: 16, filter: "blur(4px)" }}
                animate={{ opacity: 1, y: 0, filter: "blur(0)" }}
                exit={{ opacity: 0, y: -8, filter: "blur(4px)" }}
                transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
              >
                {step === "input" && (
                  <WorkflowInputStep
                    task={task}
                    rootPath={rootPath}
                    relationship={relationship}
                    maxBranches={maxBranches}
                    maxSteps={maxSteps}
                    isRunning={workflow.isRunning}
                    onTaskChange={setTask}
                    onRootPathChange={setRootPath}
                    onRelationshipChange={setRelationship}
                    onMaxBranchesChange={setMaxBranches}
                    onMaxStepsChange={setMaxSteps}
                    onRun={runWorkflow}
                    onEnsure={workflow.ensureBackends}
                    presets={workflowPresets}
                    phase={workflow.phase}
                  />
                )}

                {step === "compile" && (
                  <CompileStep
                    isRunning={workflow.isRunning}
                    timeline={workflow.timeline}
                    backends={workflow.backends}
                    compiled={workflow.compiled}
                    error={workflow.error}
                    onNext={() => setStep("rank")}
                  />
                )}

                {step === "rank" && <RankingStep ranking={workflow.ranking} onNext={() => setStep("analysis")} />}

                {step === "analysis" && (
                  <AnalysisStep
                    analyses={workflow.orchestration?.candidate_analyses ?? []}
                    collaborationPlan={workflow.orchestration?.collaboration_plan ?? []}
                    onNext={() => setStep("branches")}
                  />
                )}

                {step === "branches" && (
                  <BranchesStep
                    report={workflow.orchestration}
                    isRunning={workflow.isRunning}
                    phase={workflow.phase}
                    maxBranches={maxBranches}
                    maxSteps={maxSteps}
                    onNext={() => setStep("result")}
                  />
                )}

                {step === "result" && (
                  <ResultStep report={workflow.orchestration} onRestart={restartWorkflow} />
                )}
              </motion.div>
            </AnimatePresence>
          </div>
        </main>
      </div>
    </div>
  );
}
