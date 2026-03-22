from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess

from backend.compiler.dossier_service import DossierCompilerService
from backend.config import AppConfig, DEFAULT_CONFIG
from backend.providers import ProviderRouter
from backend.runtime.felt_state import FeltStateProjector
from backend.runtime.memory import MemoryRetriever
from backend.runtime.state_engine import StateEngine
from backend.runtime.subconscious import SubconsciousAgent
from backend.schemas import (
    BackendStatus,
    CandidateAnalysis,
    CollaborationRecommendation,
    ExecutionPlaybook,
    HiddenStateLedger,
    OrchestrationReport,
    OrchestrationRequest,
    SandboxActionAttempt,
    SandboxArtifact,
    SandboxBranchResult,
    SandboxBranchStep,
    SandboxEnvironmentResult,
    SandboxState,
    TaskFitRequest,
    TaskFitResponse,
    TaskFitScore,
)
from backend.storage import LocalJsonStore
from backend.utils import clamp, slugify, stable_score, write_json


TASK_HOURS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:hours|hour|hrs|hr)\b")
TASK_TOKEN_RE = re.compile(r"\b[a-z0-9_]{3,}\b")
FIT_WEIGHTS = {
    "technical_fit": 0.24,
    "urgency_fit": 0.16,
    "communication_outreach_fit": 0.14,
    "ambiguity_tolerance": 0.10,
    "persistence_stamina_fit": 0.14,
    "collaboration_fit": 0.08,
    "pressure_failure_risk": -0.14,
}
STRATEGIES = ("safe_mvp", "speed_first", "architecture_first", "sales_first", "balanced_push")
CODEX_BASE_URL = "https://chatgpt.com/backend-api/codex"
HERMES_CODEX_MODEL = "gpt-5.4-mini"


@dataclass
class TaskProfile:
    task: str
    hours_budget: float
    requires_code: bool
    requires_marketing: bool
    requires_ship: bool
    requires_collaboration: bool
    required_artifacts: list[str]
    keywords: set[str]


@dataclass
class BackendProposal:
    backend: str
    action: SandboxActionAttempt | None
    notes: list[str]


class DossierOrchestratorService:
    def __init__(self, store: LocalJsonStore | None = None, config: AppConfig | None = None) -> None:
        self.config = config or DEFAULT_CONFIG
        self.store = store or LocalJsonStore(self.config)
        self.compiler = DossierCompilerService(store=self.store, config=self.config)
        self.providers = ProviderRouter(self.config)
        self.memory = MemoryRetriever()
        self.state_engine = StateEngine()
        self.projector = FeltStateProjector()
        self.subconscious = SubconsciousAgent()

    def compile_dossiers(self, root_path: str, target_person: str | None = None):
        return self.compiler.compile_dossiers(
            request=self.compiler_request(root_path=root_path, target_person=target_person)
        )

    def ensure_agentic_stack(self) -> list[BackendStatus]:
        return self._ensure_agentic_stack()

    def compiler_request(self, root_path: str, target_person: str | None = None):
        from backend.schemas import DossierCompileRequest

        return DossierCompileRequest(root_path=root_path, target_person=target_person)

    def rank_task(self, request: TaskFitRequest, root_path: str | None = None) -> TaskFitResponse:
        root_path = root_path or request.root_path
        self.compiler.compile_dossiers(self.compiler_request(root_path=root_path))
        task_profile = self._task_profile(request.task)
        rankings: list[TaskFitScore] = []
        for person_id in self._person_ids_for_root(root_path):
            package = self.store.load_replica_package(person_id)
            rankings.append(self._score_candidate(package, request, task_profile))
        rankings.sort(key=lambda item: item.total_score, reverse=True)
        response = TaskFitResponse(
            task=request.task,
            relationship=request.relationship,
            selected_person_id=rankings[0].person_id if rankings else None,
            rankings=rankings,
        )
        self.store.save_task_fit_response(response)
        return response

    def orchestrate(self, request: OrchestrationRequest) -> OrchestrationReport:
        self.compiler.compile_dossiers(self.compiler_request(root_path=request.root_path))
        fit = self.rank_task(TaskFitRequest(task=request.task, relationship=request.relationship), root_path=request.root_path)
        if not fit.rankings:
            raise FileNotFoundError("No dossier-backed candidates were available to orchestrate.")
        task_profile = self._task_profile(request.task)
        winner = fit.rankings[0]
        packages = {
            ranking.person_id: self.store.load_replica_package(ranking.person_id)
            for ranking in fit.rankings
        }
        package = packages[winner.person_id]
        backend_statuses = self._ensure_agentic_stack()
        available_backends = [status.backend for status in backend_statuses if status.available]
        backend_fallback_notes: list[str] = []
        branch_results: list[SandboxBranchResult] = []
        attempted_backends: set[str] = set()
        for strategy_name in STRATEGIES[: max(1, min(request.max_branches, len(STRATEGIES)))]:
            branch_results.append(
                self._simulate_branch(
                    package=package,
                    ranking=winner,
                    task_profile=task_profile,
                    relationship=request.relationship,
                    strategy_name=strategy_name,
                    max_steps=request.max_steps,
                    orchestration_id=fit.task_fit_id,
                    available_backends=available_backends,
                    fallback_notes=backend_fallback_notes,
                    attempted_backends=attempted_backends,
                )
            )
        branch_results.sort(key=lambda item: item.score, reverse=True)
        selected_branch = branch_results[0]
        playbook = self._build_playbook(package.person_core.person_id, selected_branch, request.task)
        candidate_analyses = [
            self._build_candidate_analysis(packages[ranking.person_id], ranking, task_profile, winner.person_id)
            for ranking in fit.rankings
        ]
        collaboration_plan = self._build_collaboration_plan(fit.rankings, packages, task_profile)
        used_backends = {
            backend
            for result in branch_results
            for trace_item in result.backend_trace
            for backend in trace_item.split("+")
            if backend
        }
        for status in backend_statuses:
            status.attempted_in_run = status.backend in attempted_backends or status.backend == "python"
            status.used_in_run = status.backend in used_backends or (status.backend == "python" and not used_backends)
        report = OrchestrationReport(
            task=request.task,
            relationship=request.relationship,
            selected_person_id=winner.person_id,
            selected_strategy=selected_branch.strategy_name,
            available_backends=available_backends,
            backend_statuses=backend_statuses,
            ranking=fit.rankings,
            candidate_analyses=candidate_analyses,
            collaboration_plan=collaboration_plan,
            branch_results=branch_results,
            execution_playbook=playbook,
            backend_fallback_notes=backend_fallback_notes,
        )
        self.store.save_orchestration_report(report)
        return report

    def _person_ids_for_root(self, root_path: str) -> list[str]:
        root = Path(root_path)
        return [slugify(person_dir.name) for person_dir in sorted(root.iterdir()) if person_dir.is_dir()]

    def _task_profile(self, task: str) -> TaskProfile:
        lowered = task.lower()
        match = TASK_HOURS_RE.search(lowered)
        hours_budget = float(match.group(1)) if match else (8.0 if "same day" in lowered or "today" in lowered else 12.0)
        requires_code = any(token in lowered for token in ("build", "code", "websocket", "prototype", "loop", "backend"))
        requires_marketing = any(token in lowered for token in ("market", "users", "outreach", "pitch", "sales", "viral"))
        requires_ship = any(token in lowered for token in ("ship", "deploy", "launch", "done", "deliver"))
        requires_collaboration = any(token in lowered for token in ("someone", "team", "delegate", "help", "use all", "together"))
        assignment_prompt = any(token in lowered for token in ("who would", "who should", "suggest", "rank", "collab", "collor", "role split", "best fit"))
        required_artifacts: list[str] = []
        if requires_code:
            required_artifacts.append("working websocket loop" if "websocket" in lowered else "working prototype")
            required_artifacts.append("stable demo")
        if requires_marketing:
            required_artifacts.extend(["market narrative", "outreach batch"])
        if requires_ship:
            required_artifacts.append("ship-ready package")
        if assignment_prompt and not required_artifacts:
            required_artifacts.extend(["ranked recommendation", "collaboration plan", "execution plan"])
        elif not required_artifacts:
            required_artifacts.append("execution plan")
        return TaskProfile(
            task=task,
            hours_budget=hours_budget,
            requires_code=requires_code,
            requires_marketing=requires_marketing,
            requires_ship=requires_ship or requires_code,
            requires_collaboration=requires_collaboration or requires_marketing or assignment_prompt,
            required_artifacts=required_artifacts,
            keywords=set(TASK_TOKEN_RE.findall(lowered)),
        )

    def _score_candidate(self, package, request: TaskFitRequest, task_profile: TaskProfile) -> TaskFitScore:
        abilities = package.ability_profile.abilities
        skills = package.ability_profile.skills
        traits = package.person_core.traits
        values = package.person_core.values
        work_style = package.person_core.work_style
        baselines = package.state_model.baselines
        fears = package.person_core.fears

        technical_fit = clamp(
            (
                skills.get("backend", skills.get("frontend")).value
                + skills.get("debugging", abilities.get("systems_thinking")).value
                + abilities.get("systems_thinking").value
            )
            / 3
            + (0.08 if task_profile.requires_code else 0.0)
        )
        urgency_fit = clamp(
            (
                values.get("speed").value
                + traits.get("visible_progress_bias").value
                + baselines.get("confidence").value
                + baselines.get("motivation").value
                - baselines.get("burnout").value * 0.7
            )
            / 3.3
        )
        communication_outreach_fit = clamp(
            (
                skills.get("outreach", skills.get("product_sense")).value
                + abilities.get("communication").value
                + traits.get("warmth").value
                + traits.get("directness").value
            )
            / 4
            + (0.08 if task_profile.requires_marketing else 0.0)
        )
        ambiguity_tolerance = clamp(
            (
                traits.get("risk_tolerance").value
                + abilities.get("systems_thinking").value
                + work_style.get("architecture").value
            )
            / 3
        )
        persistence_stamina_fit = clamp(
            (
                baselines.get("energy").value
                + baselines.get("motivation").value
                + baselines.get("confidence").value
                - baselines.get("burnout").value
            )
            / 3
        )
        collaboration_fit = clamp(
            (
                work_style.get("collaboration_drive").value
                + abilities.get("emotional_intelligence").value
                + baselines.get("empathy_available").value
            )
            / 3
        )
        pressure_failure_risk = clamp(
            (
                fears.get("fear_of_failure").value
                + fears.get("fear_of_stagnation").value
                + baselines.get("burnout").value
                + package.state_model.dynamics.get("stress_reactivity").value
            )
            / 4
        )
        total_score = clamp(
            technical_fit * FIT_WEIGHTS["technical_fit"]
            + urgency_fit * FIT_WEIGHTS["urgency_fit"]
            + communication_outreach_fit * FIT_WEIGHTS["communication_outreach_fit"]
            + ambiguity_tolerance * FIT_WEIGHTS["ambiguity_tolerance"]
            + persistence_stamina_fit * FIT_WEIGHTS["persistence_stamina_fit"]
            + collaboration_fit * FIT_WEIGHTS["collaboration_fit"]
            + pressure_failure_risk * FIT_WEIGHTS["pressure_failure_risk"]
            + 0.18
        )
        confidence = clamp(0.55 + len(package.evidence_index) * 0.01 + len(package.memory_graph) * 0.004)
        rationale = (
            f"Strongest for {self._describe_strengths(technical_fit, communication_outreach_fit, urgency_fit, ambiguity_tolerance)}; "
            f"watch {self._describe_risk(pressure_failure_risk, baselines.get('burnout').value)}."
        )
        likely_failure_mode = self._likely_failure_mode(package, pressure_failure_risk, task_profile)
        return TaskFitScore(
            person_id=package.person_core.person_id,
            display_name=package.person_core.display_name,
            technical_fit=technical_fit,
            urgency_fit=urgency_fit,
            communication_outreach_fit=communication_outreach_fit,
            ambiguity_tolerance=ambiguity_tolerance,
            persistence_stamina_fit=persistence_stamina_fit,
            collaboration_fit=collaboration_fit,
            pressure_failure_risk=pressure_failure_risk,
            total_score=total_score,
            confidence=confidence,
            rationale=rationale,
            likely_failure_mode=likely_failure_mode,
        )

    def _simulate_branch(
        self,
        package,
        ranking: TaskFitScore,
        task_profile: TaskProfile,
        relationship: str,
        strategy_name: str,
        max_steps: int,
        orchestration_id: str,
        available_backends: list[str],
        fallback_notes: list[str],
        attempted_backends: set[str],
    ) -> SandboxBranchResult:
        workspace_dir = self.store.workspace_dir(orchestration_id, strategy_name)
        self.store.materialize_bootstrap(package.person_core.person_id, workspace_dir)
        hidden_state = self.state_engine.initialize(package.person_core.person_id, package.state_model)
        disabled_backends: set[str] = set()
        sandbox_state = SandboxState(
            remaining_hours=task_profile.hours_budget,
            pending_tasks=list(task_profile.required_artifacts),
            notes=[f"Strategy: {strategy_name}", f"Task: {task_profile.task}"],
        )
        steps: list[SandboxBranchStep] = []
        backend_trace: list[str] = []
        recent_events: list[dict[str, float]] = []
        for step_index in range(1, max_steps + 1):
            if sandbox_state.remaining_hours <= 0 or not sandbox_state.pending_tasks:
                break
            retrieved = self.memory.retrieve(
                package.memory_graph,
                package.memory_edges,
                task_profile.task,
                relationship,
                self.config.runtime.retrieval_top_k,
                self.config.runtime.retrieval_hops,
                package.person_core.person_id,
            )
            appraisal_event = self.subconscious.appraise(
                package,
                hidden_state,
                task_profile.task,
                relationship,
                recent_events,
                package.runtime_policy.default_strategy_overlays.get(strategy_name),
            )
            hidden_state = self.state_engine.update(hidden_state, package.state_model, appraisal_event, note=f"branch_{strategy_name}_appraisal")
            felt_state = self.projector.project(hidden_state)
            hidden_reflection = self.providers.get_for_role("subconscious_runtime").hidden_reflection(
                package.person_core.person_id,
                task_profile.task,
                felt_state,
                package.subconscious_dossier.latent_patterns,
                strategy_name,
            )
            hidden_state = self._apply_hidden_reflection(hidden_state, hidden_reflection.state_adjustments)
            action, backend_name, backend_notes = self._plan_action(
                package,
                ranking,
                task_profile,
                sandbox_state,
                felt_state,
                retrieved,
                strategy_name,
                workspace_dir,
                available_backends,
                disabled_backends,
                fallback_notes,
                attempted_backends,
                step_index,
            )
            backend_trace.append(backend_name)
            environment_response = self._evaluate_action(
                package,
                ranking,
                task_profile,
                sandbox_state,
                hidden_state,
                action,
                strategy_name,
                step_index,
            )
            previous_state = deepcopy(hidden_state)
            event = self._environment_event(task_profile, sandbox_state, action, environment_response)
            hidden_state = self.state_engine.update(
                hidden_state,
                package.state_model,
                {**appraisal_event, **event},
                note=f"branch_{strategy_name}_{action.action_family}",
            )
            artifact_delta = self._apply_environment_result(sandbox_state, environment_response)
            state_delta = self._hidden_state_delta(previous_state, hidden_state)
            snapshot_path = self._write_snapshot(workspace_dir, step_index, sandbox_state, hidden_state, action, environment_response)
            steps.append(
                SandboxBranchStep(
                    step_index=step_index,
                    intent=self._intent_for_action(action, sandbox_state),
                    attempted_action=action,
                    execution_backend=backend_name,
                    workspace_snapshot_ref=str(snapshot_path),
                    environment_response=environment_response,
                    state_delta=state_delta,
                    artifact_delta=artifact_delta,
                    backend_notes=backend_notes,
                    branch_notes=[
                        hidden_reflection.summary,
                        self._branch_personality_note(
                            package,
                            ranking,
                            task_profile,
                            sandbox_state,
                            hidden_state,
                            action,
                            environment_response,
                        ),
                    ],
                )
            )
            recent_events.append(event)
            if sandbox_state.completion_likelihood >= 0.88 and not sandbox_state.pending_tasks:
                break
        summary = self._branch_summary(package.person_core.display_name, strategy_name, sandbox_state, ranking)
        result = SandboxBranchResult(
            strategy_name=strategy_name,
            steps=steps,
            final_state=sandbox_state,
            final_hidden_state=hidden_state,
            score=self._branch_score(sandbox_state, hidden_state, ranking),
            likely_outcome=summary,
            summary=summary,
            backend_trace=backend_trace,
        )
        self._write_branch_trace(workspace_dir, result)
        return result

    def _ensure_agentic_stack(self) -> list[BackendStatus]:
        statuses = [
            self._ensure_claude_backend(),
            self._ensure_hermes_backend(),
            BackendStatus(
                backend="python",
                available=True,
                command=shutil.which("python3") or shutil.which("python") or "python3",
                install_succeeded=True,
                notes=["Deterministic in-process fallback planner."],
            ),
        ]
        return statuses

    def _ensure_claude_backend(self) -> BackendStatus:
        status = BackendStatus(backend="claude")
        command = self._resolve_backend_command("claude")
        if command is not None:
            status.available = True
            status.command = command
            status.notes.append("Claude CLI is already available.")
            status.notes.append("Claude Code does not expose a Codex OAuth provider; it will use Claude's native auth.")
            return status
        npm = shutil.which("npm")
        status.install_attempted = True
        if npm is None:
            status.notes.append("npm was not available, so Claude CLI could not be provisioned.")
            return status
        install_root = Path.cwd() / ".claude-cli"
        install_root.mkdir(parents=True, exist_ok=True)
        success, note = self._run_install_command(
            [npm, "install", "--prefix", str(install_root), "@anthropic-ai/claude-code"],
            cwd=Path.cwd(),
            timeout=180,
        )
        status.notes.append(note)
        command = self._resolve_backend_command("claude")
        if success and command is not None:
            status.available = True
            status.command = command
            status.install_succeeded = True
            status.notes.append("Provisioned Claude CLI into the workspace-local toolchain.")
        elif command is not None:
            status.available = True
            status.command = command
            status.notes.append("Claude CLI became available after the install attempt.")
        else:
            status.notes.append("Claude CLI is still unavailable after provisioning.")
        status.notes.append("Claude Code does not expose a Codex OAuth provider; it will use Claude's native auth.")
        return status

    def _ensure_hermes_backend(self) -> BackendStatus:
        status = BackendStatus(backend="hermes")
        command = self._resolve_backend_command("hermes")
        if command is not None:
            status.available = True
            status.command = command
            status.notes.append("Hermes CLI is already available.")
            if self._load_codex_cli_tokens() is not None:
                status.notes.append("Codex OAuth tokens were found in ~/.codex/auth.json and will be imported into Hermes sandboxes.")
            return status
        uv = shutil.which("uv")
        vendored_repo = Path.cwd() / "third_party" / "hermes-agent"
        status.install_attempted = True
        if uv is None:
            status.notes.append("uv was not available, so Hermes could not be provisioned.")
            return status
        if not vendored_repo.exists():
            status.notes.append("Vendored Hermes repository was not found at third_party/hermes-agent.")
            return status
        venv_dir = Path.cwd() / ".hermes-venv"
        success, note = self._run_install_command([uv, "venv", str(venv_dir), "--python", "3.11"], cwd=Path.cwd(), timeout=180)
        status.notes.append(note)
        env = dict(os.environ)
        env["VIRTUAL_ENV"] = str(venv_dir)
        env["PATH"] = f"{venv_dir / 'bin'}{os.pathsep}{env.get('PATH', '')}"
        pip_success, pip_note = self._run_install_command(
            [uv, "pip", "install", "-e", str(vendored_repo)],
            cwd=Path.cwd(),
            env=env,
            timeout=180,
        )
        status.notes.append(pip_note)
        command = self._resolve_backend_command("hermes")
        if success and pip_success and command is not None:
            status.available = True
            status.command = command
            status.install_succeeded = True
            status.notes.append("Provisioned Hermes into the workspace-local virtual environment.")
        elif command is not None:
            status.available = True
            status.command = command
            status.notes.append("Hermes became available after the install attempt.")
        else:
            status.notes.append("Hermes is still unavailable after provisioning.")
        if self._load_codex_cli_tokens() is not None:
            status.notes.append("Codex OAuth tokens were found in ~/.codex/auth.json and will be imported into Hermes sandboxes.")
        return status

    def _run_install_command(
        self,
        cmd: list[str],
        *,
        cwd: Path,
        env: dict[str, str] | None = None,
        timeout: int,
    ) -> tuple[bool, str]:
        try:
            completed = subprocess.run(
                cmd,
                cwd=cwd,
                env=env,
                capture_output=True,
                text=True,
                check=True,
                timeout=timeout,
            )
            return True, self._format_backend_note(cmd[0], completed.stdout or "completed successfully")
        except subprocess.TimeoutExpired as exc:
            return False, self._format_backend_note(cmd[0], f"timed out after {timeout}s. {self._trim_backend_text(exc.stderr or exc.stdout)}")
        except subprocess.CalledProcessError as exc:
            detail = exc.stderr or exc.stdout or str(exc)
            return False, self._format_backend_note(cmd[0], detail)

    def _resolve_backend_command(self, backend: str) -> str | None:
        local_candidates: list[Path] = []
        if backend == "claude":
            local_candidates.extend(
                [
                    Path.cwd() / ".claude-cli" / "node_modules" / ".bin" / "claude",
                    Path.cwd() / "node_modules" / ".bin" / "claude",
                ]
            )
        if backend == "hermes":
            local_candidates.append(Path.cwd() / ".hermes-venv" / "bin" / "hermes")
        for candidate in local_candidates:
            if candidate.exists():
                return str(candidate)
        resolved = shutil.which(backend)
        if resolved:
            return resolved
        return None

    def _codex_auth_path(self) -> Path:
        codex_home = os.getenv("CODEX_HOME", "").strip()
        if codex_home:
            return Path(codex_home).expanduser() / "auth.json"
        return Path.home() / ".codex" / "auth.json"

    def _load_codex_cli_tokens(self) -> dict[str, str] | None:
        auth_path = self._codex_auth_path()
        if not auth_path.is_file():
            return None
        try:
            payload = json.loads(auth_path.read_text(encoding="utf-8"))
        except Exception:
            return None
        tokens = payload.get("tokens")
        if not isinstance(tokens, dict):
            return None
        access_token = str(tokens.get("access_token", "") or "").strip()
        refresh_token = str(tokens.get("refresh_token", "") or "").strip()
        if not access_token or not refresh_token:
            return None
        clean_tokens = dict(tokens)
        clean_tokens["access_token"] = access_token
        clean_tokens["refresh_token"] = refresh_token
        return clean_tokens

    def _prepare_hermes_codex_oauth(self, workspace_dir: Path) -> str:
        hermes_home = workspace_dir / ".hermes-home"
        hermes_home.mkdir(parents=True, exist_ok=True)
        tokens = self._load_codex_cli_tokens()
        if tokens is None:
            return "Hermes did not find Codex OAuth tokens in ~/.codex/auth.json."
        auth_payload = {
            "version": 1,
            "providers": {
                "openai-codex": {
                    "tokens": tokens,
                    "auth_mode": "chatgpt",
                }
            },
            "active_provider": "openai-codex",
        }
        write_json(hermes_home / "auth.json", auth_payload)
        (hermes_home / "config.yaml").write_text(
            (
                "model:\n"
                "  provider: openai-codex\n"
                f"  base_url: {CODEX_BASE_URL}\n"
                f"  default: {HERMES_CODEX_MODEL}\n"
            ),
            encoding="utf-8",
        )
        return "Hermes imported Codex OAuth from ~/.codex/auth.json and pinned provider=openai-codex."

    def _plan_action(
        self,
        package,
        ranking: TaskFitScore,
        task_profile: TaskProfile,
        sandbox_state: SandboxState,
        felt_state,
        memories,
        strategy_name: str,
        workspace_dir: Path,
        available_backends: list[str],
        disabled_backends: set[str],
        fallback_notes: list[str],
        attempted_backends: set[str],
        step_index: int,
    ) -> tuple[SandboxActionAttempt, str, list[str]]:
        backend_notes: list[str] = []
        proposals: list[BackendProposal] = []
        for backend in self._planner_backends(available_backends, disabled_backends):
            attempted_backends.add(backend)
            proposal = self._subprocess_action(
                backend,
                package,
                task_profile,
                sandbox_state,
                felt_state,
                memories,
                strategy_name,
                workspace_dir,
            )
            backend_notes.extend(proposal.notes)
            if proposal.action is not None:
                proposals.append(proposal)
                continue
            disabled_backends.add(backend)
            fallback_notes.append(
                f"{backend} backend fell back to python planning for {package.person_core.person_id}/{strategy_name}: {proposal.notes[-1]}"
            )
        if proposals:
            chosen = self._choose_backend_action(proposals, task_profile, sandbox_state)
            backend_name = "+".join(proposal.backend for proposal in proposals)
            if len(proposals) > 1:
                families = {proposal.action.action_family for proposal in proposals if proposal.action is not None}
                if len(families) == 1:
                    backend_notes.append(f"Claude and Hermes converged on {next(iter(families))}.")
                else:
                    summary = ", ".join(
                        f"{proposal.backend}={proposal.action.action_family}"
                        for proposal in proposals
                        if proposal.action is not None
                    )
                    backend_notes.append(f"Backend plans diverged ({summary}); chose {chosen.backend}.")
            return chosen.action, backend_name, backend_notes
        fallback_notes.append(
            f"Python planner handled {package.person_core.person_id}/{strategy_name} step {step_index} after agentic planners were unavailable."
        )
        return self._python_action(package, ranking, task_profile, sandbox_state, strategy_name), "python", backend_notes

    def _planner_backends(self, available_backends: list[str], disabled_backends: set[str]) -> list[str]:
        usable = [name for name in available_backends if name != "python" and name not in disabled_backends]
        if "hermes" in usable:
            return ["hermes"]
        if "claude" in usable:
            return ["claude"]
        return usable

    def _subprocess_action(
        self,
        backend: str,
        package,
        task_profile: TaskProfile,
        sandbox_state: SandboxState,
        felt_state,
        memories,
        strategy_name: str,
        workspace_dir: Path,
    ) -> BackendProposal:
        preflight_notes: list[str] = []
        if backend == "claude":
            command = self._resolve_backend_command("claude")
            if command is None:
                return BackendProposal(backend=backend, action=None, notes=["Claude CLI was not available."])
            preflight_notes.append("Claude Code is using native Claude auth; Codex OAuth is not supported by this CLI.")
            cmd = [
                command,
                "-p",
                "--output-format",
                "json",
                "--json-schema",
                self._planner_schema(),
                "--permission-mode",
                "plan",
                "--no-session-persistence",
                "--add-dir",
                str(workspace_dir),
                "--system-prompt",
                (
                    "You are a planning-only agent inside a sandboxed simulation. "
                    "Return only valid JSON matching the provided schema. "
                    "Use only these action_family values: plan, code, debug, ask_for_help, market, delegate, ship, pivot, rest, overreach. "
                    "Do not execute tools or claim real side effects."
                ),
                self._planner_payload(package, task_profile, sandbox_state, felt_state, memories, strategy_name),
            ]
        elif backend == "hermes":
            command = self._resolve_backend_command("hermes")
            if command is None:
                return BackendProposal(backend=backend, action=None, notes=["Hermes CLI was not available."])
            has_codex_oauth = self._load_codex_cli_tokens() is not None
            preflight_notes.append(self._prepare_hermes_codex_oauth(workspace_dir))
            cmd = [
                command,
                "chat",
            ]
            if has_codex_oauth:
                cmd.extend(["--provider", "openai-codex", "-m", HERMES_CODEX_MODEL])
            cmd.extend([
                "-Q",
                "-q",
                (
                    "Return only valid JSON with keys action_family, objective, rationale, target, claimed_artifact, risk_level. "
                    "Use only these action_family values: plan, code, debug, ask_for_help, market, delegate, ship, pivot, rest, overreach. "
                    "Do not execute tools or claim real side effects.\n\n"
                    + self._planner_payload(package, task_profile, sandbox_state, felt_state, memories, strategy_name)
                ),
            ])
        else:
            return BackendProposal(backend=backend, action=None, notes=[f"Unsupported backend: {backend}."])
        try:
            if backend == "hermes":
                hermes_env = self._backend_env(backend, workspace_dir) or {}
                env_prefix = " ".join(
                    f"{name}={shlex.quote(hermes_env[name])}"
                    for name in ("HERMES_HOME", "HOME", "HERMES_CODEX_BASE_URL")
                    if name in hermes_env
                )
                shell_cmd = " ".join(shlex.quote(part) for part in cmd)
                completed = subprocess.run(
                    ["/bin/zsh", "-lc", f"{env_prefix} {shell_cmd}".strip()],
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=12,
                    cwd=workspace_dir,
                )
            else:
                completed = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=12,
                    cwd=workspace_dir,
                    env=self._backend_env(backend, workspace_dir),
                )
            data = self._normalize_backend_payload(self._extract_backend_json(completed.stdout))
            action = SandboxActionAttempt.model_validate(data)
            note = f"{backend} proposed {action.action_family}"
            if action.claimed_artifact:
                note += f" for {action.claimed_artifact}"
            return BackendProposal(backend=backend, action=action, notes=preflight_notes + [note])
        except subprocess.TimeoutExpired:
            return BackendProposal(backend=backend, action=None, notes=preflight_notes + [f"{backend} planner timed out."])
        except subprocess.CalledProcessError as exc:
            detail = exc.stderr or exc.stdout or str(exc)
            return BackendProposal(backend=backend, action=None, notes=preflight_notes + [self._format_backend_note(backend, detail)])
        except (json.JSONDecodeError, ValueError) as exc:
            return BackendProposal(backend=backend, action=None, notes=preflight_notes + [f"{backend} returned malformed JSON: {exc}"])
        except Exception as exc:  # pragma: no cover - defensive safety net
            return BackendProposal(backend=backend, action=None, notes=preflight_notes + [f"{backend} planner failed unexpectedly: {exc}"])

    def _backend_env(self, backend: str, workspace_dir: Path) -> dict[str, str] | None:
        env = dict(os.environ)
        if backend == "claude":
            env.pop("ANTHROPIC_API_KEY", None)
            return env
        if backend != "hermes":
            return env
        env = dict(os.environ)
        hermes_home = workspace_dir / ".hermes-home"
        hermes_home.mkdir(parents=True, exist_ok=True)
        env["HERMES_HOME"] = str(hermes_home.resolve())
        env["HOME"] = str(workspace_dir.resolve())
        env["HERMES_CODEX_BASE_URL"] = CODEX_BASE_URL
        return env

    def _choose_backend_action(
        self,
        proposals: list[BackendProposal],
        task_profile: TaskProfile,
        sandbox_state: SandboxState,
    ) -> BackendProposal:
        pending = set(sandbox_state.pending_tasks)

        def score(proposal: BackendProposal) -> float:
            assert proposal.action is not None
            action = proposal.action
            value = 0.0
            if action.claimed_artifact in pending:
                value += 1.0
            if task_profile.requires_code and action.action_family in {"code", "debug"}:
                value += 0.22
            if task_profile.requires_marketing and action.action_family in {"market", "delegate"}:
                value += 0.18
            if sandbox_state.remaining_hours < max(1.5, task_profile.hours_budget * 0.22) and action.action_family == "ship":
                value += 0.2
            value += stable_score(f"{proposal.backend}:{action.objective}") * 0.03
            value -= action.risk_level * 0.2
            return value

        return max((proposal for proposal in proposals if proposal.action is not None), key=score)

    def _planner_schema(self) -> str:
        return json.dumps(
            {
                "type": "object",
                "properties": {
                    "action_family": {
                        "type": "string",
                        "enum": [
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
                        ],
                    },
                    "objective": {"type": "string"},
                    "rationale": {"type": "string"},
                    "target": {"type": ["string", "null"]},
                    "claimed_artifact": {"type": ["string", "null"]},
                    "risk_level": {"type": "number"},
                },
                "required": ["action_family", "objective", "rationale", "risk_level"],
                "additionalProperties": False,
            }
        )

    def _extract_backend_json(self, text: str) -> dict[str, object]:
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("empty output")
        candidates = [cleaned]
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            candidates.append(cleaned[first_brace : last_brace + 1])
        for candidate in candidates:
            try:
                data = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict) and "result" in data and isinstance(data["result"], str):
                nested = data["result"].strip()
                if nested.startswith("{"):
                    return json.loads(nested)
            if isinstance(data, dict):
                if "content" in data and isinstance(data["content"], str) and data["content"].strip().startswith("{"):
                    return json.loads(data["content"].strip())
                return data
        raise ValueError(f"unable to parse backend output: {self._trim_backend_text(cleaned)}")

    def _normalize_backend_payload(self, data: dict[str, object]) -> dict[str, object]:
        normalized = dict(data)
        risk_level = normalized.get("risk_level")
        if isinstance(risk_level, str):
            mapping = {
                "very_low": 0.08,
                "low": 0.18,
                "medium": 0.38,
                "high": 0.68,
                "very_high": 0.88,
            }
            normalized["risk_level"] = mapping.get(risk_level.strip().lower(), 0.5)
        return normalized

    def _format_backend_note(self, backend: str, text: str | None) -> str:
        return f"{backend}: {self._trim_backend_text(text)}"

    def _trim_backend_text(self, text: str | None, limit: int = 240) -> str:
        normalized = " ".join((text or "").split())
        if not normalized:
            return "no details"
        if len(normalized) <= limit:
            return normalized
        return normalized[: limit - 3] + "..."

    def _planner_payload(self, package, task_profile: TaskProfile, sandbox_state: SandboxState, felt_state, memories, strategy_name: str) -> str:
        memory_text = " | ".join(memory.summary for memory in memories[:3]) or "No strong memory retrieved."
        return (
            f"Person: {package.person_core.display_name}\n"
            f"Strategy: {strategy_name}\n"
            f"Task: {task_profile.task}\n"
            f"Pending tasks: {', '.join(sandbox_state.pending_tasks)}\n"
            f"Remaining hours: {sandbox_state.remaining_hours:.2f}\n"
            f"Produced artifacts: {', '.join(item.name for item in sandbox_state.produced_artifacts) or 'none'}\n"
            f"Felt state: {' | '.join(felt_state.felt_state)}\n"
            f"Biases: {' | '.join(felt_state.biases)}\n"
            f"Relevant memories: {memory_text}\n"
        )

    def _python_action(self, package, ranking: TaskFitScore, task_profile: TaskProfile, sandbox_state: SandboxState, strategy_name: str) -> SandboxActionAttempt:
        produced = {artifact.name: artifact for artifact in sandbox_state.produced_artifacts}
        pending = set(sandbox_state.pending_tasks)
        if "execution plan" not in produced and sandbox_state.elapsed_hours < 0.75:
            return SandboxActionAttempt(
                action_family="plan",
                objective="Build a clear execution sequence and narrow the scope.",
                rationale="Early clarity reduces ambiguity and makes the branch legible.",
                claimed_artifact="execution plan",
                risk_level=0.18,
            )
        if "ranked recommendation" in pending:
            return SandboxActionAttempt(
                action_family="plan",
                objective="Rank the people against the actual pressure points in the task instead of picking by vibes.",
                rationale="This branch still needs a grounded recommendation before collaboration can be structured.",
                claimed_artifact="ranked recommendation",
                risk_level=0.14,
            )
        if "collaboration plan" in pending:
            return SandboxActionAttempt(
                action_family="delegate" if ranking.collaboration_fit > 0.58 else "plan",
                objective="Turn the ranking into a concrete role split with handoffs and anti-chaos guardrails.",
                rationale="The task explicitly asks how the work should be divided if collaboration is needed.",
                claimed_artifact="collaboration plan",
                risk_level=0.2,
            )
        if strategy_name == "sales_first" and "market narrative" in pending:
            return SandboxActionAttempt(
                action_family="market",
                objective="Write the market narrative and target the wedge before expanding build scope.",
                rationale="This strategy privileges external clarity before full implementation.",
                claimed_artifact="market narrative",
                risk_level=0.32,
            )
        if task_profile.requires_code and ("working websocket loop" in pending or "working prototype" in pending):
            return SandboxActionAttempt(
                action_family="code",
                objective="Build the thinnest viable technical loop that satisfies the core requirement.",
                rationale="The core build artifact is still missing.",
                claimed_artifact="working websocket loop" if "working websocket loop" in pending else "working prototype",
                risk_level=0.45 if strategy_name == "speed_first" else 0.3,
            )
        if "stable demo" in pending and any(artifact.status != "complete" for artifact in sandbox_state.produced_artifacts if "working" in artifact.name):
            return SandboxActionAttempt(
                action_family="debug",
                objective="Stabilize the working build into a demo that survives basic use.",
                rationale="The branch needs reliability before shipping or outreach.",
                claimed_artifact="stable demo",
                risk_level=0.28,
            )
        if task_profile.requires_marketing and "market narrative" in pending:
            return SandboxActionAttempt(
                action_family="market",
                objective="Craft a concrete narrative and positioning for the current build.",
                rationale="The task explicitly needs outreach or market motion the same day.",
                claimed_artifact="market narrative",
                risk_level=0.24,
            )
        if task_profile.requires_marketing and "outreach batch" in pending:
            return SandboxActionAttempt(
                action_family="delegate" if ranking.collaboration_fit > 0.62 else "market",
                objective="Send or prepare the first focused outreach batch.",
                rationale="The branch already has enough narrative to attempt external motion.",
                claimed_artifact="outreach batch",
                risk_level=0.36,
            )
        if sandbox_state.remaining_hours < max(1.2, task_profile.hours_budget * 0.18):
            return SandboxActionAttempt(
                action_family="ship",
                objective="Package the highest-value deliverable set and stop scope growth.",
                rationale="Time is the main constraint now.",
                claimed_artifact="ship-ready package",
                risk_level=0.42,
            )
        if ranking.persistence_stamina_fit < 0.5 and sandbox_state.elapsed_hours > task_profile.hours_budget * 0.45:
            return SandboxActionAttempt(
                action_family="rest",
                objective="Recover enough clarity to preserve the branch.",
                rationale="Stamina is becoming the limiting factor.",
                risk_level=0.12,
            )
        return SandboxActionAttempt(
            action_family="ship" if "ship-ready package" in pending else "plan",
            objective="Close the loop on the most valuable remaining output.",
            rationale="The branch should consolidate rather than expand.",
            claimed_artifact=sandbox_state.pending_tasks[0] if sandbox_state.pending_tasks else None,
            risk_level=0.28,
        )

    def _evaluate_action(
        self,
        package,
        ranking: TaskFitScore,
        task_profile: TaskProfile,
        sandbox_state: SandboxState,
        hidden_state: HiddenStateLedger,
        action: SandboxActionAttempt,
        strategy_name: str,
        step_index: int,
    ) -> SandboxEnvironmentResult:
        capability = self._capability_for_action(package, ranking, action.action_family)
        state_mod = (
            hidden_state.confidence * 0.14
            + hidden_state.focus * 0.1
            + hidden_state.motivation * 0.12
            - hidden_state.stress * 0.14
            - hidden_state.burnout * 0.18
        )
        strategy_bonus = self._strategy_bonus(strategy_name, action.action_family)
        prerequisite_penalty = self._prerequisite_penalty(sandbox_state, action)
        variance = (stable_score(package.person_core.person_id, strategy_name, action.action_family, str(step_index)) - 0.5) * 0.12
        raw = clamp(capability * 0.62 + state_mod + strategy_bonus + variance - prerequisite_penalty, -0.2, 1.2)
        if raw >= 0.72:
            status = "success"
        elif raw >= 0.5:
            status = "partial"
        elif raw >= 0.3:
            status = "failed"
        else:
            status = "backfired"
        time_cost = self._time_cost(action.action_family, status, strategy_name)
        progress_delta = self._progress_delta(action.action_family, status)
        quality_delta = self._quality_delta(action.action_family, status)
        confidence_effect = {"success": 0.1, "partial": 0.03, "failed": -0.06, "backfired": -0.12}[status]
        morale_effect = {"success": 0.08, "partial": 0.01, "failed": -0.05, "backfired": -0.11}[status]
        burnout_effect = {"rest": -0.12, "ask_for_help": -0.04}.get(action.action_family, 0.03 if status in {"failed", "backfired"} else 0.06)
        relationship_effect = 0.08 if action.action_family in {"ask_for_help", "delegate", "market"} and status in {"success", "partial"} else (-0.06 if status == "backfired" else 0.0)
        artifact_updates = self._artifact_updates(task_profile, sandbox_state, action, status)
        explanation = self._environment_explanation(action, status, capability, prerequisite_penalty, sandbox_state.remaining_hours)
        return SandboxEnvironmentResult(
            status=status,
            progress_delta=progress_delta,
            quality_delta=quality_delta,
            confidence_effect=confidence_effect,
            morale_effect=morale_effect,
            burnout_effect=burnout_effect,
            relationship_effect=relationship_effect,
            artifact_updates=artifact_updates,
            time_cost_hours=time_cost,
            explanation=explanation,
        )

    def _capability_for_action(self, package, ranking: TaskFitScore, action_family: str) -> float:
        skills = package.ability_profile.skills
        abilities = package.ability_profile.abilities
        work = package.person_core.work_style
        traits = package.person_core.traits
        if action_family == "plan":
            return clamp((abilities.get("systems_thinking").value + skills.get("product_sense").value + ranking.ambiguity_tolerance) / 3)
        if action_family == "code":
            return clamp((skills.get("backend").value + skills.get("debugging").value + ranking.technical_fit) / 3)
        if action_family == "debug":
            return clamp((skills.get("debugging").value + work.get("quality_focus").value + traits.get("patience").value) / 3)
        if action_family == "ask_for_help":
            return clamp((ranking.collaboration_fit + abilities.get("emotional_intelligence").value + (1 - work.get("help_seeking_delay").value)) / 3)
        if action_family == "market":
            return clamp((skills.get("outreach").value + abilities.get("communication").value + skills.get("product_sense").value) / 3)
        if action_family == "delegate":
            return clamp((ranking.collaboration_fit + traits.get("directness").value + abilities.get("communication").value) / 3)
        if action_family == "ship":
            return clamp((ranking.urgency_fit + work.get("visible_progress_bias").value + traits.get("risk_tolerance").value) / 3)
        if action_family == "pivot":
            return clamp((skills.get("product_sense").value + ranking.ambiguity_tolerance + work.get("scope_cutting_bias").value) / 3)
        if action_family == "rest":
            return clamp(0.58 + package.state_model.baselines.get("burnout").value * 0.2)
        return clamp((traits.get("risk_tolerance").value + ranking.urgency_fit - ranking.pressure_failure_risk * 0.4) / 2)

    def _strategy_bonus(self, strategy_name: str, action_family: str) -> float:
        if strategy_name == "speed_first" and action_family in {"code", "ship"}:
            return 0.08
        if strategy_name == "architecture_first" and action_family in {"plan", "debug"}:
            return 0.08
        if strategy_name == "sales_first" and action_family in {"market", "delegate"}:
            return 0.1
        if strategy_name == "safe_mvp" and action_family in {"plan", "debug", "ship"}:
            return 0.05
        if strategy_name == "balanced_push":
            return 0.04
        return 0.0

    def _prerequisite_penalty(self, sandbox_state: SandboxState, action: SandboxActionAttempt) -> float:
        produced = {artifact.name: artifact for artifact in sandbox_state.produced_artifacts}
        if action.action_family == "ship" and not any(name in produced and produced[name].status == "complete" for name in ("stable demo", "working websocket loop", "working prototype")):
            return 0.18
        if action.action_family == "debug" and not any("working" in artifact.name for artifact in sandbox_state.produced_artifacts):
            return 0.1
        if action.action_family == "market" and action.claimed_artifact == "outreach batch" and not any(artifact.name == "market narrative" and artifact.status == "complete" for artifact in sandbox_state.produced_artifacts):
            return 0.08
        return 0.0

    def _time_cost(self, action_family: str, status: str, strategy_name: str) -> float:
        base = {
            "plan": 0.8,
            "code": 1.8,
            "debug": 1.2,
            "ask_for_help": 0.5,
            "market": 1.0,
            "delegate": 0.65,
            "ship": 0.8,
            "pivot": 0.9,
            "rest": 0.6,
            "overreach": 1.5,
        }[action_family]
        if status == "partial":
            base *= 0.9
        elif status == "failed":
            base *= 1.05
        elif status == "backfired":
            base *= 1.15
        if strategy_name == "speed_first" and action_family in {"code", "ship"}:
            base *= 0.9
        return round(base, 2)

    def _progress_delta(self, action_family: str, status: str) -> float:
        base = {
            "plan": 0.08,
            "code": 0.18,
            "debug": 0.14,
            "ask_for_help": 0.06,
            "market": 0.13,
            "delegate": 0.08,
            "ship": 0.16,
            "pivot": 0.1,
            "rest": 0.02,
            "overreach": 0.2,
        }[action_family]
        multiplier = {"success": 1.0, "partial": 0.55, "failed": 0.08, "backfired": -0.05}[status]
        return round(base * multiplier, 3)

    def _quality_delta(self, action_family: str, status: str) -> float:
        base = {"plan": 0.06, "code": 0.12, "debug": 0.15, "market": 0.09, "ship": 0.08}.get(action_family, 0.04)
        multiplier = {"success": 1.0, "partial": 0.5, "failed": -0.03, "backfired": -0.08}[status]
        return round(base * multiplier, 3)

    def _artifact_updates(
        self,
        task_profile: TaskProfile,
        sandbox_state: SandboxState,
        action: SandboxActionAttempt,
        status: str,
    ) -> list[SandboxArtifact]:
        if action.claimed_artifact is None:
            return []
        artifact_status = "complete" if status == "success" else ("partial" if status == "partial" else "blocked")
        return [
            SandboxArtifact(
                name=action.claimed_artifact,
                kind="deliverable" if action.claimed_artifact in task_profile.required_artifacts else "supporting",
                status=artifact_status,
                summary=f"{action.action_family} attempted {action.claimed_artifact}",
            )
        ]

    def _environment_explanation(self, action: SandboxActionAttempt, status: str, capability: float, prerequisite_penalty: float, remaining_hours: float) -> str:
        if status == "success":
            return f"{action.action_family} landed because capability matched the moment and the branch had enough slack."
        if status == "partial":
            return f"{action.action_family} produced movement, but time or coordination constraints capped the result."
        if status == "failed":
            return f"{action.action_family} stalled because capability/time fit was too thin for the current branch."
        return f"{action.action_family} backfired under pressure; capability={capability:.2f}, prerequisite_penalty={prerequisite_penalty:.2f}, remaining_hours={remaining_hours:.2f}."

    def _environment_event(
        self,
        task_profile: TaskProfile,
        sandbox_state: SandboxState,
        action: SandboxActionAttempt,
        response: SandboxEnvironmentResult,
    ) -> dict[str, float]:
        return {
            "success_signal": max(0.0, response.progress_delta + response.quality_delta),
            "failure_signal": 0.22 if response.status == "failed" else (0.32 if response.status == "backfired" else 0.05),
            "progress_relief": max(0.0, response.progress_delta * 0.8 + response.quality_delta * 0.2),
            "effort_cost": clamp(response.time_cost_hours / max(1.0, task_profile.hours_budget)),
            "recovery": 0.18 if action.action_family == "rest" and response.status in {"success", "partial"} else (0.06 if action.action_family == "ask_for_help" and response.status in {"success", "partial"} else 0.0),
            "clarity_bonus": 0.14 if action.action_family in {"plan", "ask_for_help"} and response.status in {"success", "partial"} else 0.03,
            "help_seek_signal": 0.18 if action.action_family in {"ask_for_help", "delegate"} and response.status in {"success", "partial"} else 0.0,
            "status_risk": 0.14 if response.status in {"failed", "backfired"} else 0.04,
            "criticism": 0.12 if response.status == "backfired" else (0.05 if response.status == "failed" else 0.02),
            "deadline_pressure": clamp((task_profile.hours_budget - sandbox_state.remaining_hours) / max(1.0, task_profile.hours_budget)),
            "blocker_pressure": 0.16 if response.status in {"failed", "backfired"} else 0.04,
            "uncertainty": 0.1 if action.action_family in {"pivot", "overreach"} else 0.04,
            "threat": 0.14 if response.status == "backfired" else 0.05,
            "meaning_alignment": 0.16 if action.action_family in {"code", "market", "ship"} else 0.08,
            "friction": 0.12 if response.status == "partial" else (0.2 if response.status in {"failed", "backfired"} else 0.05),
            "task_switch_cost": 0.08 if action.action_family in {"pivot", "overreach"} else 0.02,
            "support_signal": clamp(response.relationship_effect + 0.05),
            "chronic_overload": clamp(response.time_cost_hours / max(1.0, task_profile.hours_budget) + max(0.0, response.burnout_effect)),
        }

    def _apply_environment_result(self, sandbox_state: SandboxState, response: SandboxEnvironmentResult) -> list[str]:
        artifact_delta: list[str] = []
        sandbox_state.elapsed_hours = round(sandbox_state.elapsed_hours + response.time_cost_hours, 2)
        sandbox_state.remaining_hours = clamp(sandbox_state.remaining_hours - response.time_cost_hours, low=0.0, high=999.0)
        sandbox_state.progress = clamp(sandbox_state.progress + response.progress_delta)
        sandbox_state.quality = clamp(sandbox_state.quality + response.quality_delta)
        artifact_index = {artifact.name: artifact for artifact in sandbox_state.produced_artifacts}
        for update in response.artifact_updates:
            artifact_index[update.name] = update
            artifact_delta.append(f"{update.name}:{update.status}")
            if update.status == "complete" and update.name in sandbox_state.pending_tasks:
                sandbox_state.pending_tasks.remove(update.name)
            if update.name == "outreach batch":
                sandbox_state.outreach_attempts.append(update.summary)
        sandbox_state.produced_artifacts = list(artifact_index.values())
        if response.relationship_effect > 0:
            sandbox_state.team_assumptions.append("Supportive response remained available.")
        elif response.relationship_effect < 0:
            sandbox_state.team_assumptions.append("Relationship strain increased after a failed attempt.")
        sandbox_state.notes.append(response.explanation)
        completeness = 1.0 - (len(sandbox_state.pending_tasks) / max(1, len(sandbox_state.pending_tasks) + len(sandbox_state.produced_artifacts)))
        sandbox_state.completion_likelihood = clamp(completeness * 0.55 + sandbox_state.progress * 0.25 + sandbox_state.quality * 0.2)
        sandbox_state.notes = sandbox_state.notes[-10:]
        sandbox_state.team_assumptions = sandbox_state.team_assumptions[-8:]
        sandbox_state.outreach_attempts = sandbox_state.outreach_attempts[-8:]
        return artifact_delta

    def _write_snapshot(
        self,
        workspace_dir: Path,
        step_index: int,
        sandbox_state: SandboxState,
        hidden_state: HiddenStateLedger,
        action: SandboxActionAttempt,
        response: SandboxEnvironmentResult,
    ) -> Path:
        snapshot_dir = workspace_dir / "snapshots"
        snapshot_path = snapshot_dir / f"step_{step_index:02d}.json"
        write_json(
            snapshot_path,
            {
                "sandbox_state": sandbox_state.model_dump(mode="json"),
                "hidden_state": hidden_state.model_dump(mode="json"),
                "attempted_action": action.model_dump(mode="json"),
                "environment_response": response.model_dump(mode="json"),
            },
        )
        return snapshot_path

    def _write_branch_trace(self, workspace_dir: Path, result: SandboxBranchResult) -> None:
        write_json(workspace_dir / "branch_trace.json", result.model_dump(mode="json"))
        write_json(
            workspace_dir / "artifact_ledger.json",
            [artifact.model_dump(mode="json") for artifact in result.final_state.produced_artifacts],
        )

    def _apply_hidden_reflection(self, hidden_state: HiddenStateLedger, adjustments: dict[str, float]) -> HiddenStateLedger:
        updated = deepcopy(hidden_state)
        for key, delta in adjustments.items():
            if hasattr(updated, key):
                setattr(updated, key, clamp(getattr(updated, key) + delta))
        updated.history.append({"note": "orchestrator_hidden_reflection", "adjustments": adjustments})
        return updated

    def _hidden_state_delta(self, previous: HiddenStateLedger, current: HiddenStateLedger) -> dict[str, float]:
        fields = (
            "energy",
            "stress",
            "focus",
            "confidence",
            "motivation",
            "empathy_available",
            "burnout",
            "morale",
            "defensiveness",
            "urgency",
            "perceived_support",
        )
        return {field: round(getattr(current, field) - getattr(previous, field), 3) for field in fields}

    def _branch_score(self, sandbox_state: SandboxState, hidden_state: HiddenStateLedger, ranking: TaskFitScore) -> float:
        completion = sandbox_state.completion_likelihood
        artifact_completeness = clamp(len([item for item in sandbox_state.produced_artifacts if item.status == "complete"]) / max(1, len(sandbox_state.produced_artifacts) or 1))
        time_efficiency = clamp(sandbox_state.remaining_hours / max(1.0, sandbox_state.elapsed_hours + sandbox_state.remaining_hours))
        burnout_cost = hidden_state.burnout
        confidence_stability = clamp(hidden_state.confidence - hidden_state.defensiveness * 0.3)
        relationship_preservation = clamp(0.55 + (0.02 * len([note for note in sandbox_state.team_assumptions if "Supportive" in note])) - (0.03 * len([note for note in sandbox_state.team_assumptions if "strain" in note])))
        survivability = clamp(ranking.persistence_stamina_fit * 0.5 + hidden_state.energy * 0.2 + hidden_state.morale * 0.3)
        return clamp(
            completion * 0.24
            + artifact_completeness * 0.16
            + sandbox_state.quality * 0.14
            + time_efficiency * 0.1
            + confidence_stability * 0.12
            + relationship_preservation * 0.1
            + survivability * 0.14
            - burnout_cost * 0.12
        )

    def _branch_summary(self, display_name: str, strategy_name: str, sandbox_state: SandboxState, ranking: TaskFitScore) -> str:
        return (
            f"{display_name} using {strategy_name} reached progress {sandbox_state.progress:.2f}, "
            f"quality {sandbox_state.quality:.2f}, and completion likelihood {sandbox_state.completion_likelihood:.2f}. "
            f"Most likely failure mode remained: {ranking.likely_failure_mode}."
        )

    def _intent_for_action(self, action: SandboxActionAttempt, sandbox_state: SandboxState) -> str:
        return f"Use {action.action_family} to reduce the pending set: {', '.join(sandbox_state.pending_tasks[:3]) or 'none'}."

    def _build_playbook(self, person_id: str, branch: SandboxBranchResult, task: str) -> ExecutionPlaybook:
        ordered_steps = [
            f"{index}. {step.attempted_action.objective} ({step.attempted_action.action_family}; expected result: {step.environment_response.status})"
            for index, step in enumerate(branch.steps, start=1)
        ]
        checkpoints = [
            artifact.name
            for artifact in branch.final_state.produced_artifacts
            if artifact.status in {"complete", "partial"}
        ]
        risks = []
        if branch.final_hidden_state.burnout > 0.35:
            risks.append("Burnout rises materially late in the branch; scope must stay narrow.")
        if branch.final_hidden_state.defensiveness > 0.45:
            risks.append("Criticism sensitivity rises if the branch gets challenged mid-flight.")
        if not risks:
            risks.append("Main risk is losing time to unnecessary scope growth.")
        fallback_moves = [
            "Cut the scope to the smallest demo that preserves the core wedge.",
            "If coding slips, switch to narrative + outreach with a tighter MVP promise.",
            "If outreach underperforms, ship the demo privately and collect targeted feedback.",
        ]
        expected_deliverables = [artifact.name for artifact in branch.final_state.produced_artifacts if artifact.status == "complete"] or ["execution plan"]
        summary = f"Execute {task} through the {branch.strategy_name} branch used by {person_id}."
        return ExecutionPlaybook(
            person_id=person_id,
            strategy_name=branch.strategy_name,
            summary=summary,
            ordered_steps=ordered_steps,
            checkpoints=checkpoints,
            risks=risks,
            fallback_moves=fallback_moves,
            expected_deliverables=expected_deliverables,
        )

    def _build_candidate_analysis(
        self,
        package,
        ranking: TaskFitScore,
        task_profile: TaskProfile,
        selected_person_id: str,
    ) -> CandidateAnalysis:
        recommended_role = self._recommended_role(package, ranking, task_profile, ranking.person_id == selected_person_id)
        strengths = self._candidate_strengths(package, ranking, task_profile)
        watchouts = self._candidate_watchouts(package, ranking, task_profile)
        fit_summary = (
            f"{package.person_core.display_name} fits best as {recommended_role.lower()} because "
            f"{self._describe_strengths(ranking.technical_fit, ranking.communication_outreach_fit, ranking.urgency_fit, ranking.ambiguity_tolerance)} "
            f"shows up clearly in the dossier. The pressure pattern to watch is: {ranking.likely_failure_mode}"
        )
        return CandidateAnalysis(
            person_id=ranking.person_id,
            display_name=ranking.display_name,
            recommended_role=recommended_role,
            fit_summary=fit_summary,
            strengths=strengths,
            watchouts=watchouts,
            collaboration_style=self._collaboration_style(package, ranking),
            best_use_case=self._best_use_case(package, ranking, task_profile),
        )

    def _recommended_role(self, package, ranking: TaskFitScore, task_profile: TaskProfile, is_selected: bool) -> str:
        if task_profile.requires_code and ranking.technical_fit >= max(ranking.communication_outreach_fit, ranking.collaboration_fit):
            return "Primary technical lead" if is_selected else "Technical partner"
        if task_profile.requires_marketing and ranking.communication_outreach_fit >= max(ranking.technical_fit, ranking.collaboration_fit):
            return "Narrative and outreach lead"
        if ranking.collaboration_fit >= 0.7 and ranking.ambiguity_tolerance >= 0.58:
            return "Integrator and strategist"
        if ranking.urgency_fit >= 0.68:
            return "Sprint driver"
        return "Scoped execution support"

    def _candidate_strengths(self, package, ranking: TaskFitScore, task_profile: TaskProfile) -> list[str]:
        strengths: list[str] = []
        work_style = package.person_core.work_style
        skills = package.ability_profile.skills
        if ranking.technical_fit >= 0.65:
            strengths.append("Turns ambiguous work into concrete build steps without waiting for perfect clarity.")
        if ranking.communication_outreach_fit >= 0.65:
            strengths.append("Can translate the work into a story other people can immediately follow or buy into.")
        if ranking.urgency_fit >= 0.63:
            strengths.append("Handles same-day pressure better than most of the group when momentum is visible.")
        if work_style.get("architecture").value >= 0.65:
            strengths.append("Naturally organizes the system and keeps the overall workflow coherent.")
        if task_profile.requires_collaboration and ranking.collaboration_fit >= 0.58:
            strengths.append("Can hold a shared loop together if ownership stays explicit.")
        if not strengths:
            strengths.append("Best used on bounded tasks with clear ownership and visible checkpoints.")
        return strengths[:4]

    def _candidate_watchouts(self, package, ranking: TaskFitScore, task_profile: TaskProfile) -> list[str]:
        watchouts: list[str] = []
        baselines = package.state_model.baselines
        work_style = package.person_core.work_style
        if ranking.pressure_failure_risk >= 0.62:
            watchouts.append("Pressure can flip this person from high-conviction into overreach or confidence collapse.")
        if baselines.get("burnout").value >= 0.32:
            watchouts.append("Burnout is already in the background, so the plan needs visible wins instead of endless expansion.")
        if work_style.get("help_seeking_delay").value >= 0.58:
            watchouts.append("May wait too long before surfacing blockers unless check-ins are enforced.")
        if work_style.get("overengineering_tendency").value >= 0.62 and task_profile.requires_code:
            watchouts.append("Could spend too much time improving architecture when the branch really needs a thin demo.")
        if ranking.collaboration_fit < 0.45 and task_profile.requires_collaboration:
            watchouts.append("Shared ownership will get messy unless this person has a tightly bounded surface area.")
        if not watchouts:
            watchouts.append("Main risk is mild scope drift rather than a hard breakdown.")
        return watchouts[:4]

    def _collaboration_style(self, package, ranking: TaskFitScore) -> str:
        traits = package.person_core.traits
        work_style = package.person_core.work_style
        if traits.get("directness").value >= 0.62 and traits.get("warmth").value >= 0.58:
            return "Direct, energizing, and fast-moving; works best with explicit ownership and tight feedback loops."
        if ranking.collaboration_fit >= 0.65:
            return "Collaborative and adaptive, but still needs clear lanes to avoid duplicate effort."
        if work_style.get("collaboration_drive").value >= 0.55:
            return "Willing to collaborate when the plan is concrete; vague collaboration will slow them down."
        return "Better as a bounded contributor than as the center of a shared execution surface."

    def _best_use_case(self, package, ranking: TaskFitScore, task_profile: TaskProfile) -> str:
        if task_profile.requires_code and ranking.technical_fit >= 0.65:
            return "Best when the team needs someone to own the core build, triage blockers, and keep the system coherent."
        if task_profile.requires_marketing and ranking.communication_outreach_fit >= 0.65:
            return "Best when the team needs narrative, outreach, and external-facing motion without losing substance."
        if task_profile.requires_collaboration and ranking.collaboration_fit >= 0.58:
            return "Best when the work needs a translator between people, roles, and execution pressure."
        return "Best when the task can be scoped cleanly and handed off with concrete checkpoints."

    def _build_collaboration_plan(
        self,
        rankings: list[TaskFitScore],
        packages: dict[str, object],
        task_profile: TaskProfile,
    ) -> list[CollaborationRecommendation]:
        if not rankings:
            return []
        lead = rankings[0]
        lead_package = packages[lead.person_id]
        plan = [
            CollaborationRecommendation(
                person_id=lead.person_id,
                display_name=lead.display_name,
                role="Lead owner",
                why=(
                    f"Highest total fit ({lead.total_score:.2f}) with the strongest combination of "
                    f"{self._describe_strengths(lead.technical_fit, lead.communication_outreach_fit, lead.urgency_fit, lead.ambiguity_tolerance)}."
                ),
                handoff="Own the final call stack, keep the plan narrow, and push work out as explicit subproblems rather than shared chaos.",
                coordination_risk=self._coordination_risk(lead_package, lead),
            )
        ]
        support_pool: list[tuple[float, TaskFitScore]] = []
        for candidate in rankings[1:]:
            complement = self._complementarity_score(lead, candidate, task_profile)
            if complement >= 0.42:
                support_pool.append((complement, candidate))
        support_pool.sort(key=lambda item: item[0], reverse=True)
        for complement, candidate in support_pool[:3]:
            package = packages[candidate.person_id]
            plan.append(
                CollaborationRecommendation(
                    person_id=candidate.person_id,
                    display_name=candidate.display_name,
                    role=self._support_role(lead, candidate, task_profile),
                    why=(
                        f"Adds complementary coverage with complement score {complement:.2f}; "
                        f"strongest edge is {self._support_edge(candidate, task_profile)}."
                    ),
                    handoff=self._support_handoff(candidate, task_profile),
                    coordination_risk=self._coordination_risk(package, candidate),
                )
            )
        return plan

    def _complementarity_score(self, lead: TaskFitScore, candidate: TaskFitScore, task_profile: TaskProfile) -> float:
        value = candidate.total_score * 0.34 + candidate.collaboration_fit * 0.18 + candidate.ambiguity_tolerance * 0.08
        if task_profile.requires_code:
            value += max(0.0, candidate.technical_fit - lead.technical_fit * 0.7) * 0.26
        if task_profile.requires_marketing:
            value += max(0.0, candidate.communication_outreach_fit - lead.communication_outreach_fit * 0.7) * 0.24
        if task_profile.requires_collaboration and not (task_profile.requires_code or task_profile.requires_marketing):
            value += candidate.communication_outreach_fit * 0.12 + candidate.urgency_fit * 0.08
        value -= candidate.pressure_failure_risk * 0.1
        return clamp(value)

    def _support_role(self, lead: TaskFitScore, candidate: TaskFitScore, task_profile: TaskProfile) -> str:
        if task_profile.requires_marketing and candidate.communication_outreach_fit >= max(candidate.technical_fit, candidate.collaboration_fit):
            return "Narrative / outreach partner"
        if task_profile.requires_code and candidate.technical_fit >= max(candidate.communication_outreach_fit, candidate.collaboration_fit):
            return "Technical partner"
        if candidate.collaboration_fit >= 0.58:
            return "Integrator / coordination support"
        return "Scoped execution support"

    def _support_edge(self, candidate: TaskFitScore, task_profile: TaskProfile) -> str:
        if task_profile.requires_marketing and candidate.communication_outreach_fit >= 0.6:
            return "outward communication and positioning"
        if task_profile.requires_code and candidate.technical_fit >= 0.6:
            return "technical execution depth"
        if candidate.collaboration_fit >= 0.58:
            return "keeping coordination legible"
        return "reliable bounded execution"

    def _support_handoff(self, candidate: TaskFitScore, task_profile: TaskProfile) -> str:
        if task_profile.requires_marketing and candidate.communication_outreach_fit >= 0.6:
            return "Give them the outward-facing surface: message framing, outreach batch, and feedback loop synthesis."
        if task_profile.requires_code and candidate.technical_fit >= 0.6:
            return "Give them a hard technical slice with a precise definition of done and a short sync cadence."
        if candidate.collaboration_fit >= 0.58:
            return "Use them to translate the plan into clear ownership, follow-ups, and deconflicted next steps."
        return "Keep the task narrow, concrete, and independently checkable."

    def _coordination_risk(self, package, ranking: TaskFitScore) -> str:
        work_style = package.person_core.work_style
        baselines = package.state_model.baselines
        if ranking.pressure_failure_risk >= 0.62:
            return "High unless scope is aggressively bounded and visible wins arrive early."
        if baselines.get("burnout").value >= 0.32:
            return "Moderate because fatigue can make communication narrower late in the sprint."
        if work_style.get("help_seeking_delay").value >= 0.58:
            return "Moderate because blockers may stay hidden unless check-ins are explicit."
        return "Low if ownership is explicit and the handoff surface stays narrow."

    def _branch_personality_note(
        self,
        package,
        ranking: TaskFitScore,
        task_profile: TaskProfile,
        sandbox_state: SandboxState,
        hidden_state: HiddenStateLedger,
        action: SandboxActionAttempt,
        response: SandboxEnvironmentResult,
    ) -> str:
        notes: list[str] = []
        display_name = package.person_core.display_name
        work_style = package.person_core.work_style
        traits = package.person_core.traits
        if action.action_family in {"plan", "debug"} and work_style.get("architecture").value >= 0.62:
            notes.append(f"{display_name} naturally shifts into coherence mode here, trying to make the system legible before widening scope.")
        if action.action_family in {"market", "delegate"} and package.ability_profile.skills.get("outreach").value >= 0.56:
            notes.append("External motion is psychologically useful in this branch because social traction reinforces internal momentum.")
        if response.status in {"failed", "backfired"} and ranking.pressure_failure_risk >= 0.58:
            notes.append("A miss at this moment threatens self-image, so the next best move is to cut scope rather than escalate ambition.")
        if response.status == "success" and traits.get("visible_progress_bias").value >= 0.6:
            notes.append("Visible progress materially stabilizes confidence for this person.")
        if hidden_state.burnout >= 0.48 or (
            sandbox_state.remaining_hours <= task_profile.hours_budget * 0.28 and ranking.persistence_stamina_fit < 0.58
        ):
            notes.append("Late-branch stamina is now part of the decision surface, not just a background risk.")
        if not notes:
            notes.append("This step is mostly about preserving branch coherence and not letting the plan dissolve into noise.")
        return " ".join(notes)

    def _describe_strengths(self, technical_fit: float, outreach_fit: float, urgency_fit: float, ambiguity_tolerance: float) -> str:
        dimensions = {
            "technical execution": technical_fit,
            "outreach/positioning": outreach_fit,
            "deadline handling": urgency_fit,
            "ambiguous strategy work": ambiguity_tolerance,
        }
        ordered = sorted(dimensions.items(), key=lambda item: item[1], reverse=True)
        return " and ".join(name for name, _ in ordered[:2])

    def _describe_risk(self, pressure_failure_risk: float, burnout: float) -> str:
        if pressure_failure_risk > 0.62 and burnout > 0.3:
            return "pressure-triggered burnout or overreach"
        if pressure_failure_risk > 0.62:
            return "confidence collapse under pressure"
        if burnout > 0.3:
            return "late-branch stamina decay"
        return "scope drift more than collapse"

    def _likely_failure_mode(self, package, pressure_failure_risk: float, task_profile: TaskProfile) -> str:
        if pressure_failure_risk > 0.62 and task_profile.requires_marketing:
            return "tries to do both build and market, then loses coherence or morale."
        if pressure_failure_risk > 0.62:
            return "locks into a too-ambitious execution path and runs hot."
        if task_profile.requires_marketing and package.ability_profile.skills.get("outreach").value < 0.5:
            return "build succeeds more than the outward distribution loop."
        return "branch slows from scope growth rather than hard failure."
