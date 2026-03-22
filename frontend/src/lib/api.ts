import type {
  BackendStatus,
  DossierCompileResponse,
  OrchestrationReport,
  TaskFitResponse,
  WorkflowRequest,
} from "@/types/orchestrator";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${detail}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  ensureAgentStack() {
    return request<BackendStatus[]>("/backends/ensure", { method: "POST" });
  },
  compileDossiers(rootPath: string) {
    return request<DossierCompileResponse>("/dossiers/compile", {
      method: "POST",
      body: JSON.stringify({ root_path: rootPath }),
    });
  },
  rankTask(task: string, rootPath: string, relationship: string) {
    return request<TaskFitResponse>("/tasks/rank", {
      method: "POST",
      body: JSON.stringify({ task, root_path: rootPath, relationship }),
    });
  },
  orchestrate({ task, rootPath, relationship, maxBranches, maxSteps }: WorkflowRequest) {
    return request<OrchestrationReport>("/orchestrations", {
      method: "POST",
      body: JSON.stringify({
        task,
        root_path: rootPath,
        relationship,
        max_branches: maxBranches,
        max_steps: maxSteps,
      }),
    });
  },
};
