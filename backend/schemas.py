from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class SourcePointer(BaseModel):
    source_file: str
    line_start: int | None = None
    line_end: int | None = None
    conversation_id: str | None = None


class EvidenceSpan(BaseModel):
    message_ids: list[str] = Field(default_factory=list)
    excerpt: str
    source: SourcePointer


class CorpusCreateRequest(BaseModel):
    name: str
    root_path: str
    description: str | None = None
    target_person: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class CorpusRecord(BaseModel):
    corpus_id: str = Field(default_factory=lambda: new_id("corpus"))
    name: str
    root_path: str
    description: str | None = None
    target_person: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class NormalizedMessage(BaseModel):
    message_id: str = Field(default_factory=lambda: new_id("msg"))
    author: str
    content: str
    timestamp: datetime | None = None
    conversation_id: str | None = None
    recipient: str | None = None
    channel: str | None = None
    source: SourcePointer
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChunkRecord(BaseModel):
    chunk_id: str = Field(default_factory=lambda: new_id("chunk"))
    corpus_id: str
    person_id: str | None = None
    message_ids: list[str]
    start_index: int
    end_index: int
    token_estimate: int
    overlap_from_previous: list[str] = Field(default_factory=list)


class CoverageLedger(BaseModel):
    corpus_id: str
    message_ids: list[str]
    chunk_ids: list[str]
    uncovered_message_ids: list[str]


class EvidenceIndexEntry(BaseModel):
    person_id: str
    facet: str
    summary: str
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    confidence: float = 0.5


class HeldOutExample(BaseModel):
    person_id: str
    prompt_context: str
    expected_response: str
    relationship: str = "peer"
    evidence: list[EvidenceSpan] = Field(default_factory=list)


class TraitScore(BaseModel):
    value: float
    confidence: float
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    notes: str | None = None


class MemoryItem(BaseModel):
    memory_id: str = Field(default_factory=lambda: new_id("mem"))
    person_id: str
    kind: Literal["episodic", "semantic_self", "social", "procedural"]
    summary: str
    valence: float = 0.0
    salience: float = 0.5
    tags: list[str] = Field(default_factory=list)
    participants: list[str] = Field(default_factory=list)
    relationship: str | None = None
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class MemoryEdge(BaseModel):
    edge_id: str = Field(default_factory=lambda: new_id("edge"))
    person_id: str
    source_memory_id: str
    target_memory_id: str
    relation: Literal["supports", "contradicts", "about_person", "same_theme", "same_event", "same_relationship"]
    weight: float = 0.5


class AnalyzerFinding(BaseModel):
    role: Literal[
        "linguistic_style",
        "social_graph",
        "memory_extraction",
        "values_fears",
        "work_behavior",
        "dynamic_state_cues",
        "relationship_modeling",
    ]
    person_id: str
    chunk_id: str
    summary: str
    metrics: dict[str, float] = Field(default_factory=dict)
    attributes: dict[str, TraitScore] = Field(default_factory=dict)
    memories: list[MemoryItem] = Field(default_factory=list)
    relationships: dict[str, dict[str, float]] = Field(default_factory=dict)
    contradictions: list[str] = Field(default_factory=list)


class PersonCandidate(BaseModel):
    person_id: str
    display_name: str
    rank_score: float
    message_count: int
    centrality_score: float
    decision_involvement_score: float
    cross_reference_score: float
    evidence: list[EvidenceSpan] = Field(default_factory=list)


class PersonCore(BaseModel):
    person_id: str
    display_name: str
    identity_narrative: list[str] = Field(default_factory=list)
    traits: dict[str, TraitScore] = Field(default_factory=dict)
    values: dict[str, TraitScore] = Field(default_factory=dict)
    fears: dict[str, TraitScore] = Field(default_factory=dict)
    work_style: dict[str, TraitScore] = Field(default_factory=dict)
    contradictions: list[str] = Field(default_factory=list)


class AbilityProfile(BaseModel):
    person_id: str
    abilities: dict[str, TraitScore] = Field(default_factory=dict)
    skills: dict[str, TraitScore] = Field(default_factory=dict)


class RelationshipAdapters(BaseModel):
    person_id: str
    adapters: dict[str, dict[str, TraitScore]] = Field(default_factory=dict)


class StateModel(BaseModel):
    person_id: str
    baselines: dict[str, TraitScore] = Field(default_factory=dict)
    dynamics: dict[str, TraitScore] = Field(default_factory=dict)


class StyleProfile(BaseModel):
    person_id: str
    style: dict[str, TraitScore] = Field(default_factory=dict)
    favorite_patterns: list[str] = Field(default_factory=list)


class ConsciousSelfView(BaseModel):
    person_id: str
    self_view_lines: list[str] = Field(default_factory=list)
    perceived_strengths: list[str] = Field(default_factory=list)
    perceived_limitations: list[str] = Field(default_factory=list)
    felt_state_language: list[str] = Field(default_factory=list)


class SubconsciousDossier(BaseModel):
    person_id: str
    hidden_drivers: dict[str, TraitScore] = Field(default_factory=dict)
    latent_patterns: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    triggers: dict[str, TraitScore] = Field(default_factory=dict)
    relationship_tensions: list[str] = Field(default_factory=list)
    state_schema: dict[str, Any] = Field(default_factory=dict)


class RuntimePolicy(BaseModel):
    person_id: str
    allowed_actions: list[str] = Field(default_factory=lambda: ["respond", "plan", "ask_question", "simulate_work"])
    default_strategy_overlays: dict[str, dict[str, float]] = Field(default_factory=dict)
    loop_rules: list[str] = Field(default_factory=list)
    execution_posture: dict[str, Any] = Field(default_factory=dict)
    sandbox_posture: dict[str, Any] = Field(default_factory=dict)


class SynthesisReport(BaseModel):
    person_id: str
    summary: list[str] = Field(default_factory=list)
    contradiction_map: list[str] = Field(default_factory=list)
    stable_patterns: list[str] = Field(default_factory=list)
    dynamic_patterns: list[str] = Field(default_factory=list)
    research_notes: list[str] = Field(default_factory=list)


class ReplicaPackage(BaseModel):
    person_core: PersonCore
    ability_profile: AbilityProfile
    relationship_adapters: RelationshipAdapters
    state_model: StateModel
    style_profile: StyleProfile
    memory_graph: list[MemoryItem]
    conscious_self_view: ConsciousSelfView
    subconscious_dossier: SubconsciousDossier
    runtime_policy: RuntimePolicy
    synthesis_report: SynthesisReport
    evidence_index: list[EvidenceIndexEntry] = Field(default_factory=list)
    held_out_examples: list[HeldOutExample] = Field(default_factory=list)
    memory_edges: list[MemoryEdge] = Field(default_factory=list)
    compiled_at: datetime = Field(default_factory=utc_now)


class RocketRideConfig(BaseModel):
    enabled: bool = False
    uri: str | None = None
    apikey: str | None = None
    pipeline_path: str | None = None
    task_token: str | None = None
    threads: int | None = None
    use_existing: bool = True
    ttl_seconds: int | None = None
    args: list[str] = Field(default_factory=list)


class RocketRidePersonContext(BaseModel):
    person_id: str
    display_name: str
    summary: str
    strengths: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    relationships: list[str] = Field(default_factory=list)
    deployment_recommendation: str = ""
    confidence: float = 0.55


class RocketRideCorpusResult(BaseModel):
    enabled: bool = False
    used: bool = False
    pipeline_path: str | None = None
    task_token: str | None = None
    payload_path: str | None = None
    people: list[RocketRidePersonContext] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    raw_result: dict[str, Any] = Field(default_factory=dict)


class CompileCorpusRequest(BaseModel):
    target_person: str | None = None
    deep_target_person: str | None = None
    rocketride: RocketRideConfig | None = None


class CompileCorpusResponse(BaseModel):
    corpus: CorpusRecord
    persons: list[PersonCandidate]
    compiled_person_ids: list[str]
    coverage: CoverageLedger
    rocketride: RocketRideCorpusResult | None = None


class DossierSource(BaseModel):
    person_id: str
    display_name: str
    root_path: str
    identity: str
    values: str
    goals: str
    fears: str
    motivations: str
    constraints: str
    decision_style: str
    relationships: str
    communication_style: str
    current_state: str
    memory: str
    source_files: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class DossierCompileRequest(BaseModel):
    root_path: str
    target_person: str | None = None
    force_recompile: bool = True


class DossierCompileResponse(BaseModel):
    root_path: str
    compiled_person_ids: list[str]
    bootstrap_files: dict[str, list[str]] = Field(default_factory=dict)
    compiled_at: datetime = Field(default_factory=utc_now)


class TaskFitRequest(BaseModel):
    task: str
    root_path: str = "persons"
    relationship: str = "peer"


class TaskFitScore(BaseModel):
    person_id: str
    display_name: str
    technical_fit: float
    urgency_fit: float
    communication_outreach_fit: float
    ambiguity_tolerance: float
    persistence_stamina_fit: float
    collaboration_fit: float
    pressure_failure_risk: float
    total_score: float
    confidence: float
    rationale: str
    likely_failure_mode: str


class TaskFitResponse(BaseModel):
    task_fit_id: str = Field(default_factory=lambda: new_id("taskfit"))
    task: str
    relationship: str = "peer"
    selected_person_id: str | None = None
    rankings: list[TaskFitScore] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class CandidateAnalysis(BaseModel):
    person_id: str
    display_name: str
    recommended_role: str
    fit_summary: str
    strengths: list[str] = Field(default_factory=list)
    watchouts: list[str] = Field(default_factory=list)
    collaboration_style: str
    best_use_case: str


class CollaborationRecommendation(BaseModel):
    person_id: str
    display_name: str
    role: str
    why: str
    handoff: str
    coordination_risk: str


class HiddenStateLedger(BaseModel):
    person_id: str
    energy: float = 0.6
    stress: float = 0.3
    focus: float = 0.6
    confidence: float = 0.6
    motivation: float = 0.6
    empathy_available: float = 0.6
    burnout: float = 0.2
    morale: float = 0.6
    defensiveness: float = 0.2
    urgency: float = 0.4
    perceived_support: float = 0.5
    history: list[dict[str, Any]] = Field(default_factory=list)


class FeltStatePacket(BaseModel):
    felt_state: list[str] = Field(default_factory=list)
    biases: list[str] = Field(default_factory=list)
    priorities: list[str] = Field(default_factory=list)


class HiddenReflection(BaseModel):
    summary: str
    impulses: list[str] = Field(default_factory=list)
    state_adjustments: dict[str, float] = Field(default_factory=dict)
    retrieved_drivers: list[str] = Field(default_factory=list)


class ActionIntent(BaseModel):
    action_type: Literal["respond", "plan", "ask_question", "simulate_work"]
    reasoning_summary: str
    target: str
    message_or_plan: str
    confidence: float


class RuntimeTurnRecord(BaseModel):
    step: int
    hidden_reflection: HiddenReflection
    hidden_state: HiddenStateLedger
    felt_state: FeltStatePacket
    action: ActionIntent
    outcome: dict[str, Any]
    memory_updates: list[MemoryItem] = Field(default_factory=list)


class SessionTurnSummary(BaseModel):
    prompt: str
    visible_output: str
    mode: Literal["respond", "simulate", "branches"]
    relationship: str = "peer"
    strategy_name: str | None = None
    active_goal: str | None = None
    trace_steps: int = 0
    hidden_state: HiddenStateLedger
    created_at: datetime = Field(default_factory=utc_now)


class GoalFrame(BaseModel):
    goal_id: str = Field(default_factory=lambda: new_id("goal"))
    summary: str
    source_prompt: str
    priority: float = 0.5
    progress: float = 0.0
    status: Literal["active", "completed", "deferred"] = "active"
    created_at: datetime = Field(default_factory=utc_now)


class RelationshipSnapshot(BaseModel):
    relationship: str
    trust: float = 0.55
    strain: float = 0.25
    familiarity: float = 0.5
    support_expectation: float = 0.5
    history_notes: list[str] = Field(default_factory=list)


class RespondRequest(BaseModel):
    prompt: str
    relationship: str = "peer"
    target_strategy: str | None = None
    session_id: str | None = None


class SimulateRequest(BaseModel):
    task: str
    relationship: str = "peer"
    max_steps: int = 6
    target_strategy: str | None = None
    session_id: str | None = None


class BranchSimulationRequest(BaseModel):
    task: str
    relationship: str = "peer"
    max_steps: int = 6
    overlays: dict[str, dict[str, float]] = Field(default_factory=dict)
    session_id: str | None = None


class RuntimeResponse(BaseModel):
    person_id: str
    session_id: str | None = None
    branch_id: str | None = None
    mode: Literal["respond", "simulate", "branches"]
    visible_output: str
    hidden_state: HiddenStateLedger
    trace: list[RuntimeTurnRecord]


class BranchOutcome(BaseModel):
    branch_id: str = Field(default_factory=lambda: new_id("branch"))
    strategy_name: str
    runtime: RuntimeResponse
    score: float
    summary: str


class ReplayTurnDelta(BaseModel):
    turn_index: int
    prompt: str
    original_output: str
    replay_output: str
    output_similarity: float
    hidden_state_delta: float
    notes: list[str] = Field(default_factory=list)


class SessionReplayReport(BaseModel):
    replay_id: str = Field(default_factory=lambda: new_id("replay"))
    person_id: str
    source_session_id: str
    replay_session_id: str
    prompts_replayed: int
    average_output_similarity: float
    average_hidden_state_delta: float
    stability_score: float
    drift_risk: float
    turn_deltas: list[ReplayTurnDelta] = Field(default_factory=list)
    summary: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class SessionAnalyticsReport(BaseModel):
    analytics_id: str = Field(default_factory=lambda: new_id("analytics"))
    person_id: str
    session_id: str
    mode: Literal["respond", "simulate", "branches", "evaluation"] = "respond"
    prompts_count: int = 0
    turn_count: int = 0
    average_stress: float = 0.0
    peak_stress: float = 0.0
    average_confidence: float = 0.0
    burnout_load: float = 0.0
    goal_completion_ratio: float = 0.0
    active_goals: list[str] = Field(default_factory=list)
    completed_goals: list[str] = Field(default_factory=list)
    relationship_drift: dict[str, float] = Field(default_factory=dict)
    interruption_load: float = 0.0
    blocker_load: float = 0.0
    help_seeking_rate: float = 0.0
    trajectory_notes: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class BranchComparisonItem(BaseModel):
    branch_id: str
    strategy_name: str
    score: float
    visible_output: str
    final_stress: float
    final_confidence: float
    final_burnout: float
    key_notes: list[str] = Field(default_factory=list)


class BranchComparisonReport(BaseModel):
    comparison_id: str = Field(default_factory=lambda: new_id("branchcmp"))
    person_id: str
    source_session_id: str | None = None
    task: str
    relationship: str = "peer"
    best_strategy: str
    score_spread: float = 0.0
    branch_count: int = 0
    winner_margin: float = 0.0
    divergence_summary: list[str] = Field(default_factory=list)
    branches: list[BranchComparisonItem] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class EvaluationCalibration(BaseModel):
    held_out_count: int = 0
    evidence_density: float = 0.0
    memory_depth: float = 0.0
    contradiction_pressure: float = 0.0
    replay_stability: float = 0.0
    confidence_calibration: float = 0.0
    judge_disagreement: float = 0.0
    calibration_curve: dict[str, float] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


class EvaluationReport(BaseModel):
    evaluation_id: str = Field(default_factory=lambda: new_id("eval"))
    replica_id: str
    held_out_similarity: float
    relationship_realism: float
    state_consistency: float
    branch_realism: float
    replay_stability: float = 0.0
    judge_disagreement: float = 0.0
    human_judge_proxy: float
    overall_score: float
    ensemble_breakdown: dict[str, float] = Field(default_factory=dict)
    calibration: EvaluationCalibration = Field(default_factory=EvaluationCalibration)
    replay_reports: list[SessionReplayReport] = Field(default_factory=list)
    disagreement_notes: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    judge_notes: list[str] = Field(default_factory=list)


class RuntimeSession(BaseModel):
    session_id: str = Field(default_factory=lambda: new_id("session"))
    person_id: str
    mode: Literal["respond", "simulate", "branches", "evaluation"] = "respond"
    relationship: str = "peer"
    strategy_name: str | None = None
    branch_id: str | None = None
    workspace_dir: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    last_updated_at: datetime = Field(default_factory=utc_now)
    hidden_state: HiddenStateLedger
    memory_graph: list[MemoryItem] = Field(default_factory=list)
    memory_edges: list[MemoryEdge] = Field(default_factory=list)
    prompts: list[str] = Field(default_factory=list)
    turn_summaries: list[SessionTurnSummary] = Field(default_factory=list)
    goals: list[GoalFrame] = Field(default_factory=list)
    relationship_snapshots: dict[str, RelationshipSnapshot] = Field(default_factory=dict)


class SandboxArtifact(BaseModel):
    artifact_id: str = Field(default_factory=lambda: new_id("artifact"))
    name: str
    kind: str
    status: Literal["planned", "partial", "complete", "blocked"] = "planned"
    summary: str


class SandboxState(BaseModel):
    elapsed_hours: float = 0.0
    remaining_hours: float = 8.0
    progress: float = 0.0
    quality: float = 0.0
    completion_likelihood: float = 0.0
    produced_artifacts: list[SandboxArtifact] = Field(default_factory=list)
    pending_tasks: list[str] = Field(default_factory=list)
    external_commitments: list[str] = Field(default_factory=list)
    outreach_attempts: list[str] = Field(default_factory=list)
    team_assumptions: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class SandboxActionAttempt(BaseModel):
    action_family: Literal[
        "plan",
        "code",
        "debug",
        "ask_for_help",
        "market",
        "delegate",
        "ship",
        "pivot",
        "rest",
        "overreach",
    ]
    objective: str
    rationale: str
    target: str | None = None
    claimed_artifact: str | None = None
    risk_level: float = 0.5


class SandboxEnvironmentResult(BaseModel):
    status: Literal["success", "partial", "failed", "backfired"]
    progress_delta: float = 0.0
    quality_delta: float = 0.0
    confidence_effect: float = 0.0
    morale_effect: float = 0.0
    burnout_effect: float = 0.0
    relationship_effect: float = 0.0
    artifact_updates: list[SandboxArtifact] = Field(default_factory=list)
    time_cost_hours: float = 0.0
    explanation: str


class SandboxBranchStep(BaseModel):
    step_index: int
    intent: str
    attempted_action: SandboxActionAttempt
    execution_backend: str
    workspace_snapshot_ref: str | None = None
    environment_response: SandboxEnvironmentResult
    state_delta: dict[str, float] = Field(default_factory=dict)
    artifact_delta: list[str] = Field(default_factory=list)
    backend_notes: list[str] = Field(default_factory=list)
    branch_notes: list[str] = Field(default_factory=list)


class SandboxBranchResult(BaseModel):
    branch_id: str = Field(default_factory=lambda: new_id("sbranch"))
    strategy_name: str
    steps: list[SandboxBranchStep] = Field(default_factory=list)
    final_state: SandboxState = Field(default_factory=SandboxState)
    final_hidden_state: HiddenStateLedger
    score: float = 0.0
    likely_outcome: str = ""
    summary: str = ""
    backend_trace: list[str] = Field(default_factory=list)


class ExecutionPlaybook(BaseModel):
    playbook_id: str = Field(default_factory=lambda: new_id("playbook"))
    person_id: str
    strategy_name: str
    summary: str
    ordered_steps: list[str] = Field(default_factory=list)
    checkpoints: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    fallback_moves: list[str] = Field(default_factory=list)
    expected_deliverables: list[str] = Field(default_factory=list)


class OrchestrationRequest(BaseModel):
    task: str
    root_path: str = "persons"
    relationship: str = "peer"
    max_branches: int = 5
    max_steps: int = 6
    compile_if_missing: bool = True


class BackendStatus(BaseModel):
    backend: Literal["claude", "hermes", "python"]
    available: bool = False
    command: str | None = None
    install_attempted: bool = False
    install_succeeded: bool = False
    attempted_in_run: bool = False
    used_in_run: bool = False
    notes: list[str] = Field(default_factory=list)


class OrchestrationReport(BaseModel):
    orchestration_id: str = Field(default_factory=lambda: new_id("orch"))
    task: str
    relationship: str = "peer"
    selected_person_id: str
    selected_strategy: str
    available_backends: list[str] = Field(default_factory=list)
    backend_statuses: list[BackendStatus] = Field(default_factory=list)
    ranking: list[TaskFitScore] = Field(default_factory=list)
    candidate_analyses: list[CandidateAnalysis] = Field(default_factory=list)
    collaboration_plan: list[CollaborationRecommendation] = Field(default_factory=list)
    branch_results: list[SandboxBranchResult] = Field(default_factory=list)
    execution_playbook: ExecutionPlaybook
    backend_fallback_notes: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
