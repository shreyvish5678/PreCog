import { startTransition, useMemo, useState } from "react";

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
  isRunning: boolean;
  error: string | null;
  timeline: Array<{ title: string; detail: string; tone: "good" | "warn" | "bad" }>;
};

const initialState: WorkflowState = {
  backends: null,
  compiled: null,
  ranking: null,
  orchestration: null,
  isRunning: false,
  error: null,
  timeline: [],
};

export function useWorkflow() {
  const [state, setState] = useState<WorkflowState>(initialState);

  const rawCache = useMemo(
    () => ({
      backends: state.backends,
      compiled: state.compiled,
      ranking: state.ranking,
      orchestration: state.orchestration,
    }),
    [state.backends, state.compiled, state.ranking, state.orchestration],
  );

  async function ensureBackends() {
    setState((current) => ({ ...current, isRunning: true, error: null }));
    try {
      const backends = await api.ensureAgentStack();
      startTransition(() => {
        setState((current) => ({
          ...current,
          backends,
          isRunning: false,
          timeline: [{ title: "Agent stack", detail: `Detected ${backends.length} backends.`, tone: "good" }],
        }));
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      setState((current) => ({ ...current, isRunning: false, error: message }));
    }
  }

  async function runWorkflow(request: WorkflowRequest) {
    setState((current) => ({
      ...current,
      isRunning: true,
      error: null,
      timeline: [],
    }));
    try {
      const backends = await api.ensureAgentStack();
      const compiled = await api.compileDossiers(request.rootPath);
      const ranking = await api.rankTask(request.task, request.rootPath, request.relationship);
      const orchestration = await api.orchestrate(request);
      startTransition(() => {
        setState({
          backends,
          compiled,
          ranking,
          orchestration,
          isRunning: false,
          error: null,
          timeline: [
            { title: "Ensure stack", detail: backends.map((item) => item.backend).join(", "), tone: "good" },
            { title: "Compile dossiers", detail: `Compiled ${compiled.compiled_person_ids.length} dossiers from ${request.rootPath}.`, tone: "good" },
            { title: "Rank", detail: `Selected ${ranking.selected_person_id ?? "no one"} as the best-fit lead.`, tone: "good" },
            {
              title: "Orchestrate",
              detail: `Winner ${orchestration.selected_person_id} using ${orchestration.selected_strategy}.`,
              tone: "good",
            },
          ],
        });
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      setState((current) => ({
        ...current,
        isRunning: false,
        error: message,
        timeline: [...current.timeline, { title: "Workflow error", detail: message, tone: "bad" }],
      }));
    }
  }

  return {
    ...state,
    rawCache,
    ensureBackends,
    runWorkflow,
  };
}
