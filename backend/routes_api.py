from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.schemas import (
    BackendStatus,
    BranchSimulationRequest,
    BranchComparisonReport,
    CompileCorpusRequest,
    CompileCorpusResponse,
    CorpusCreateRequest,
    CorpusRecord,
    DossierCompileRequest,
    DossierCompileResponse,
    EvaluationReport,
    OrchestrationReport,
    OrchestrationRequest,
    PersonCandidate,
    RespondRequest,
    RuntimeSession,
    RuntimeResponse,
    SessionAnalyticsReport,
    SessionReplayReport,
    SimulateRequest,
    TaskFitRequest,
    TaskFitResponse,
)
from backend.services import AppServices


def create_api_router(services: AppServices) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @router.post("/corpora", response_model=CorpusRecord)
    def create_corpus(request: CorpusCreateRequest) -> CorpusRecord:
        return services.compiler.create_corpus(request)

    @router.post("/corpora/{corpus_id}/compile", response_model=CompileCorpusResponse)
    def compile_corpus(corpus_id: str, request: CompileCorpusRequest) -> CompileCorpusResponse:
        try:
            return services.compiler.compile_corpus(corpus_id, request)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/corpora/{corpus_id}/persons", response_model=list[PersonCandidate])
    def list_persons(corpus_id: str) -> list[PersonCandidate]:
        return services.compiler.list_persons(corpus_id)

    @router.post("/dossiers/compile", response_model=DossierCompileResponse)
    def compile_dossiers(request: DossierCompileRequest) -> DossierCompileResponse:
        try:
            return services.dossier_compiler.compile_dossiers(request)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/backends/ensure", response_model=list[BackendStatus])
    def ensure_agent_stack() -> list[BackendStatus]:
        return services.orchestrator.ensure_agentic_stack()

    @router.post("/replicas/{person_id}/respond", response_model=RuntimeResponse)
    def respond(person_id: str, request: RespondRequest) -> RuntimeResponse:
        try:
            return services.runtime.respond(person_id, request)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/replicas/{person_id}/simulate", response_model=RuntimeResponse)
    def simulate(person_id: str, request: SimulateRequest) -> RuntimeResponse:
        try:
            return services.runtime.simulate(person_id, request)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/replicas/{person_id}/branches")
    def simulate_branches(person_id: str, request: BranchSimulationRequest):
        try:
            return services.runtime.branch_simulate(person_id, request)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/replicas/{person_id}/branch-comparisons", response_model=list[BranchComparisonReport])
    def list_branch_comparisons(person_id: str) -> list[BranchComparisonReport]:
        return services.runtime.list_branch_comparisons(person_id)

    @router.get("/replicas/{person_id}/sessions", response_model=list[RuntimeSession])
    def list_sessions(person_id: str) -> list[RuntimeSession]:
        return services.runtime.list_sessions(person_id)

    @router.get("/replicas/{person_id}/analytics", response_model=list[SessionAnalyticsReport])
    def list_session_analytics(person_id: str) -> list[SessionAnalyticsReport]:
        return services.runtime.list_session_analytics(person_id)

    @router.post("/tasks/rank", response_model=TaskFitResponse)
    def rank_task(request: TaskFitRequest) -> TaskFitResponse:
        try:
            return services.orchestrator.rank_task(request)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/orchestrations", response_model=OrchestrationReport)
    def orchestrate(request: OrchestrationRequest) -> OrchestrationReport:
        try:
            return services.orchestrator.orchestrate(request)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/sessions/{session_id}", response_model=RuntimeSession)
    def get_session(session_id: str) -> RuntimeSession:
        try:
            return services.runtime.get_session(session_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/sessions/{session_id}/analytics", response_model=SessionAnalyticsReport)
    def get_session_analytics(session_id: str) -> SessionAnalyticsReport:
        try:
            return services.runtime.get_session_analytics(session_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/sessions/{session_id}/replay", response_model=SessionReplayReport)
    def replay_session(session_id: str) -> SessionReplayReport:
        try:
            return services.runtime.replay_session(session_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/replicas/{person_id}/replays", response_model=list[SessionReplayReport])
    def list_replays(person_id: str) -> list[SessionReplayReport]:
        return services.store.list_replay_reports(person_id)

    @router.post("/evaluations/{replica_id}", response_model=EvaluationReport)
    def evaluate(replica_id: str) -> EvaluationReport:
        try:
            return services.evaluator.evaluate(replica_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
