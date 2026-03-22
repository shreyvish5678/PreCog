import { useDeferredValue, useState } from "react";
import { motion } from "framer-motion";

import { Navbar } from "@/components/Navbar";
import { BranchExplorer } from "@/components/demo/BranchExplorer";
import { CandidateAnalysisGrid } from "@/components/demo/CandidateAnalysisGrid";
import { CollaborationPlanPanel } from "@/components/demo/CollaborationPlanPanel";
import { OutcomeHero } from "@/components/demo/OutcomeHero";
import { PlaybookPanel } from "@/components/demo/PlaybookPanel";
import { RankingTable } from "@/components/demo/RankingTable";
import { RawArtifactsPanel } from "@/components/demo/RawArtifactsPanel";
import { StatusRail } from "@/components/demo/StatusRail";
import { WorkflowControls } from "@/components/demo/WorkflowControls";
import { teamRankingPrompt, ultraDeepPrompt, websocketSprintPrompt } from "@/data/presets";
import { useWorkflow } from "@/hooks/useWorkflow";

const presets = [
  { label: "Team ranking", value: teamRankingPrompt },
  { label: "Websocket sprint", value: websocketSprintPrompt },
  { label: "Ultra deep", value: ultraDeepPrompt },
];

export default function DemoPage() {
  const workflow = useWorkflow();
  const [task, setTask] = useState(teamRankingPrompt);
  const [rootPath, setRootPath] = useState("persons");
  const [relationship, setRelationship] = useState("peer");
  const [maxBranches, setMaxBranches] = useState(3);
  const [maxSteps, setMaxSteps] = useState(3);
  const deferredOrchestration = useDeferredValue(workflow.orchestration);

  return (
    <div className="min-h-screen bg-background text-foreground">
      <Navbar />
      <main className="relative overflow-hidden px-5 pb-20 pt-10 md:px-8">
        <div className="pointer-events-none absolute inset-0 deck-grid opacity-25" />
        <div className="pointer-events-none absolute inset-0 deck-noise opacity-30" />
        <div className="pointer-events-none absolute inset-0 deck-vignette" />

        <div className="relative z-10 mx-auto max-w-7xl space-y-8">
          <motion.section
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="space-y-4"
          >
            <div className="space-y-3">
              <div className="text-[11px] uppercase tracking-[0.24em] text-white/45">Live orchestrator</div>
              <h1 className="max-w-5xl text-4xl font-semibold text-white md:text-6xl">
                Real dossier ranking, real Hermes-backed planning, and a branch explorer that shows the whole execution story.
              </h1>
              <p className="max-w-3xl text-sm leading-7 text-white/62 md:text-base">
                This page talks to the FastAPI backend, compiles `persons/`, ranks candidates for the prompt, asks Hermes on Codex
                for planning steps, and renders the winning collaboration + playbook path.
              </p>
            </div>

            <div className="deck-panel rounded-[32px] p-6 md:p-7">
              <WorkflowControls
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
                onRun={() => workflow.runWorkflow({ task, rootPath, relationship, maxBranches, maxSteps })}
                onEnsure={workflow.ensureBackends}
                presets={presets}
              />
            </div>
          </motion.section>

          <div className="grid gap-6 xl:grid-cols-[0.36fr_0.64fr]">
            <StatusRail isRunning={workflow.isRunning} timeline={workflow.timeline} backends={workflow.backends} error={workflow.error} />
            <OutcomeHero report={deferredOrchestration} />
          </div>

          <div className="grid gap-6 xl:grid-cols-[0.58fr_0.42fr]">
            <RankingTable ranking={workflow.ranking} />
            <CollaborationPlanPanel items={deferredOrchestration?.collaboration_plan ?? []} />
          </div>

          <div className="grid gap-6 xl:grid-cols-[0.6fr_0.4fr]">
            <CandidateAnalysisGrid items={deferredOrchestration?.candidate_analyses ?? []} />
            <PlaybookPanel playbook={deferredOrchestration?.execution_playbook ?? null} />
          </div>

          <BranchExplorer items={deferredOrchestration?.branch_results ?? []} />
          <RawArtifactsPanel payload={workflow.rawCache} />
        </div>
      </main>
    </div>
  );
}
