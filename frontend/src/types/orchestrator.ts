export type BackendStatus = {
  backend: "claude" | "hermes" | "python";
  available: boolean;
  command?: string | null;
  install_attempted: boolean;
  install_succeeded: boolean;
  attempted_in_run: boolean;
  used_in_run: boolean;
  notes: string[];
};

export type DossierCompileResponse = {
  root_path: string;
  compiled_person_ids: string[];
  bootstrap_files: Record<string, string[]>;
  compiled_at: string;
};

export type TaskFitScore = {
  person_id: string;
  display_name: string;
  technical_fit: number;
  urgency_fit: number;
  communication_outreach_fit: number;
  ambiguity_tolerance: number;
  persistence_stamina_fit: number;
  collaboration_fit: number;
  pressure_failure_risk: number;
  total_score: number;
  confidence: number;
  rationale: string;
  likely_failure_mode: string;
};

export type TaskFitResponse = {
  task_fit_id: string;
  task: string;
  relationship: string;
  selected_person_id?: string | null;
  rankings: TaskFitScore[];
  created_at: string;
};

export type CandidateAnalysis = {
  person_id: string;
  display_name: string;
  recommended_role: string;
  fit_summary: string;
  strengths: string[];
  watchouts: string[];
  collaboration_style: string;
  best_use_case: string;
};

export type CollaborationRecommendation = {
  person_id: string;
  display_name: string;
  role: string;
  why: string;
  handoff: string;
  coordination_risk: string;
};

export type SandboxArtifact = {
  artifact_id: string;
  name: string;
  kind: string;
  status: "planned" | "partial" | "complete" | "blocked";
  summary: string;
};

export type SandboxState = {
  elapsed_hours: number;
  remaining_hours: number;
  progress: number;
  quality: number;
  completion_likelihood: number;
  produced_artifacts: SandboxArtifact[];
  pending_tasks: string[];
  external_commitments: string[];
  outreach_attempts: string[];
  team_assumptions: string[];
  notes: string[];
};

export type SandboxActionAttempt = {
  action_family:
    | "plan"
    | "code"
    | "debug"
    | "ask_for_help"
    | "market"
    | "delegate"
    | "ship"
    | "pivot"
    | "rest"
    | "overreach";
  objective: string;
  rationale: string;
  target?: string | null;
  claimed_artifact?: string | null;
  risk_level: number;
};

export type SandboxEnvironmentResult = {
  status: "success" | "partial" | "failed" | "backfired";
  progress_delta: number;
  quality_delta: number;
  confidence_effect: number;
  morale_effect: number;
  burnout_effect: number;
  relationship_effect: number;
  artifact_updates: SandboxArtifact[];
  time_cost_hours: number;
  explanation: string;
};

export type SandboxBranchStep = {
  step_index: number;
  intent: string;
  attempted_action: SandboxActionAttempt;
  execution_backend: string;
  workspace_snapshot_ref?: string | null;
  environment_response: SandboxEnvironmentResult;
  state_delta: Record<string, number>;
  artifact_delta: string[];
  backend_notes: string[];
  branch_notes: string[];
};

export type HiddenStateLedger = Record<string, unknown>;

export type SandboxBranchResult = {
  branch_id: string;
  strategy_name: string;
  steps: SandboxBranchStep[];
  final_state: SandboxState;
  final_hidden_state: HiddenStateLedger;
  score: number;
  likely_outcome: string;
  summary: string;
  backend_trace: string[];
};

export type ExecutionPlaybook = {
  playbook_id: string;
  person_id: string;
  strategy_name: string;
  summary: string;
  ordered_steps: string[];
  checkpoints: string[];
  risks: string[];
  fallback_moves: string[];
  expected_deliverables: string[];
};

export type OrchestrationReport = {
  orchestration_id: string;
  task: string;
  relationship: string;
  selected_person_id: string;
  selected_strategy: string;
  available_backends: string[];
  backend_statuses: BackendStatus[];
  ranking: TaskFitScore[];
  candidate_analyses: CandidateAnalysis[];
  collaboration_plan: CollaborationRecommendation[];
  branch_results: SandboxBranchResult[];
  execution_playbook: ExecutionPlaybook;
  backend_fallback_notes: string[];
  created_at: string;
};

export type WorkflowRequest = {
  task: string;
  rootPath: string;
  relationship: string;
  maxBranches: number;
  maxSteps: number;
};
