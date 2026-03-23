import { startTransition, useState } from "react";

import { api } from "@/lib/api";
import type {
  BackendStatus,
  DossierCompileResponse,
  OrchestrationReport,
  TaskFitResponse,
  WorkflowRequest,
} from "@/types/orchestrator";

type WorkflowState = {
  backends: BackendStatus[] | null;
  compiled: DossierCompileResponse | null;
  ranking: TaskFitResponse | null;
  orchestration: OrchestrationReport | null;
  phase: "idle" | "preparing" | "compiling" | "ranking" | "branching" | "complete";
  isRunning: boolean;
  error: string | null;
  timeline: Array<{ title: string; detail: string; tone: "good" | "warn" | "bad" }>;
};

const initialState: WorkflowState = {
  backends: null,
  compiled: null,
  ranking: null,
  orchestration: null,
  phase: "idle",
  isRunning: false,
  error: null,
  timeline: [],
};

export function useWorkflow() {
  const [state, setState] = useState<WorkflowState>(initialState);

  async function ensureBackends() {
    setState((current) => ({ ...current, isRunning: true, error: null }));
    try {
      const backends = await api.ensureAgentStack();
      startTransition(() => {
        setState((current) => ({
          ...current,
          backends,
          phase: "idle",
          isRunning: false,
          timeline: [{ title: "AI stack ready", detail: "Prepared the local reasoning stack for analysis and simulation.", tone: "good" }],
        }));
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      setState((current) => ({ ...current, isRunning: false, error: message }));
    }
  }

  async function runWorkflow(request: WorkflowRequest) {
    setState((current) => ({
      ...initialState,
      phase: "preparing",
      isRunning: true,
    }));
    try {
      const backends = await api.ensureAgentStack();
      startTransition(() => {
        setState((current) => ({
          ...current,
          backends,
          phase: "compiling",
          timeline: [
            { title: "AI stack ready", detail: "Prepared the local reasoning stack for analysis and simulation.", tone: "good" },
            { title: "Building profiles", detail: "Turning your local people context into comparable execution profiles.", tone: "warn" },
          ],
        }));
      });
      const compiled = await api.compileDossiers(request.rootPath);
      startTransition(() => {
        setState((current) => ({
          ...current,
          compiled,
          phase: "ranking",
          timeline: [
            { title: "AI stack ready", detail: "Prepared the local reasoning stack for analysis and simulation.", tone: "good" },
            {
              title: "Profiles loaded",
              detail: `Loaded ${compiled.compiled_person_ids.length} people from ${request.rootPath}.`,
              tone: "good",
            },
            { title: "Ranking candidates", detail: "Comparing fit, pressure patterns, and collaboration risk for this scenario.", tone: "warn" },
          ],
        }));
      });
      const ranking = await api.rankTask(request.task, request.rootPath, request.relationship);
      startTransition(() => {
        setState((current) => ({
          ...current,
          ranking,
          phase: "branching",
          timeline: [
            { title: "AI stack ready", detail: "Prepared the local reasoning stack for analysis and simulation.", tone: "good" },
            {
              title: "Profiles loaded",
              detail: `Loaded ${compiled.compiled_person_ids.length} people from ${request.rootPath}.`,
              tone: "good",
            },
            {
              title: "Lead identified",
              detail: `${ranking.selected_person_id ?? "No lead"} is the current best fit for the scenario.`,
              tone: "good",
            },
            {
              title: "Exploring futures",
              detail: `Simulating up to ${request.maxBranches} branches with ${request.maxSteps} steps each to find the clearest path.`,
              tone: "warn",
            },
          ],
        }));
      });
      const orchestration = await api.orchestrate(request);
      startTransition(() => {
        setState({
          backends,
          compiled,
          ranking,
          orchestration,
          phase: "complete",
          isRunning: false,
          error: null,
          timeline: [
            { title: "AI stack ready", detail: "Prepared the local reasoning stack for analysis and simulation.", tone: "good" },
            { title: "Profiles loaded", detail: `Loaded ${compiled.compiled_person_ids.length} people from ${request.rootPath}.`, tone: "good" },
            { title: "Lead identified", detail: `${ranking.selected_person_id ?? "No lead"} is the current best fit for the scenario.`, tone: "good" },
            {
              title: "Winning path selected",
              detail: `Explored ${orchestration.branch_results.length} branches and chose ${orchestration.selected_strategy} for ${orchestration.selected_person_id}.`,
              tone: "good",
            },
          ],
        });
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      setState((current) => ({
        ...current,
        phase: "idle",
        isRunning: false,
        error: message,
        timeline: [...current.timeline, { title: "Workflow error", detail: message, tone: "bad" }],
      }));
    }
  }

  return {
    ...state,
    ensureBackends,
    runWorkflow,
  };
}
