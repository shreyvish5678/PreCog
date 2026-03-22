from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

from backend.config import AppConfig, DEFAULT_CONFIG
from backend.providers import ProviderRouter
from backend.schemas import (
    ActionIntent,
    BranchComparisonItem,
    BranchComparisonReport,
    BranchOutcome,
    BranchSimulationRequest,
    GoalFrame,
    HiddenReflection,
    HiddenStateLedger,
    MemoryEdge,
    MemoryItem,
    ReplicaPackage,
    RelationshipSnapshot,
    ReplayTurnDelta,
    RespondRequest,
    SessionAnalyticsReport,
    SessionReplayReport,
    SessionTurnSummary,
    RuntimeSession,
    RuntimeResponse,
    RuntimeTurnRecord,
    SimulateRequest,
    utc_now,
)
from backend.storage import LocalJsonStore
from backend.utils import clamp
from backend.runtime.environment import SimulationEnvironment
from backend.runtime.felt_state import FeltStateProjector
from backend.runtime.memory import MemoryRetriever
from backend.runtime.memory_store import MemoryStore
from backend.runtime.state_engine import StateEngine
from backend.runtime.subconscious import SubconsciousAgent


class ReplicaRuntimeService:
    def __init__(self, store: LocalJsonStore | None = None, config: AppConfig | None = None) -> None:
        self.config = config or DEFAULT_CONFIG
        self.store = store or LocalJsonStore(self.config)
        self.providers = ProviderRouter(self.config)
        self.memory_store = MemoryStore(self.store.memory_db_path())
        self.memory = MemoryRetriever(self.memory_store)
        self.state_engine = StateEngine()
        self.projector = FeltStateProjector()
        self.subconscious = SubconsciousAgent()
        self.environment = SimulationEnvironment(self.config.simulation)

    def respond(self, person_id: str, request: RespondRequest) -> RuntimeResponse:
        package = self.store.load_replica_package(person_id)
        session = self._get_or_create_session(package, mode="respond", relationship=request.relationship, session_id=request.session_id)
        trace, final_state, visible_output = self._run_loop(
            package=package,
            session=session,
            prompt=request.prompt,
            relationship=request.relationship,
            max_steps=1,
            strategy_name=request.target_strategy,
        )
        response = RuntimeResponse(
            person_id=person_id,
            session_id=session.session_id,
            branch_id=session.branch_id,
            mode="respond",
            visible_output=visible_output,
            hidden_state=final_state,
            trace=trace,
        )
        self._save_runtime_trace(person_id, "respond", response, {"prompt": request.prompt, "relationship": request.relationship})
        return response

    def simulate(self, person_id: str, request: SimulateRequest) -> RuntimeResponse:
        package = self.store.load_replica_package(person_id)
        session = self._get_or_create_session(package, mode="simulate", relationship=request.relationship, session_id=request.session_id)
        trace, final_state, visible_output = self._run_loop(
            package=package,
            session=session,
            prompt=request.task,
            relationship=request.relationship,
            max_steps=request.max_steps or self.config.runtime.default_steps,
            strategy_name=request.target_strategy,
        )
        response = RuntimeResponse(
            person_id=person_id,
            session_id=session.session_id,
            branch_id=session.branch_id,
            mode="simulate",
            visible_output=visible_output,
            hidden_state=final_state,
            trace=trace,
        )
        self._save_runtime_trace(person_id, "simulate", response, {"task": request.task, "relationship": request.relationship})
        return response

    def branch_simulate(self, person_id: str, request: BranchSimulationRequest) -> list[BranchOutcome]:
        package = self.store.load_replica_package(person_id)
        base_session = self._get_or_create_session(package, mode="branches", relationship=request.relationship, session_id=request.session_id)
        overlays = request.overlays or package.runtime_policy.default_strategy_overlays
        outcomes: list[BranchOutcome] = []
        for strategy_name, overlay in overlays.items():
            branch_session = self._create_branch_session(base_session, package, request.relationship, strategy_name)
            trace, final_state, visible_output = self._run_loop(
                package=deepcopy(package),
                session=branch_session,
                prompt=request.task,
                relationship=request.relationship,
                max_steps=request.max_steps,
                strategy_name=strategy_name,
                strategy_overlay=overlay,
            )
            runtime = RuntimeResponse(
                person_id=person_id,
                session_id=branch_session.session_id,
                branch_id=branch_session.branch_id,
                mode="branches",
                visible_output=visible_output,
                hidden_state=final_state,
                trace=trace,
            )
            score = self._score_branch(trace, final_state, overlay)
            outcomes.append(
                BranchOutcome(
                    strategy_name=strategy_name,
                    runtime=runtime,
                    score=score,
                    summary=f"{strategy_name} produced {visible_output}",
                )
            )
        self._save_runtime_trace(
            person_id,
            "branches",
            [outcome.model_dump(mode="json") for outcome in outcomes],
            {"task": request.task, "relationship": request.relationship, "overlays": overlays},
        )
        comparison = self._build_branch_comparison(person_id, base_session.session_id, request.task, request.relationship, outcomes)
        self.store.save_branch_comparison(comparison)
        return outcomes

    def replay_session(self, session_id: str, max_prompts: int | None = None) -> SessionReplayReport:
        original_session = self.store.load_session(session_id)
        package = self.store.load_replica_package(original_session.person_id)
        replay_session = RuntimeSession(
            person_id=original_session.person_id,
            mode=original_session.mode,
            relationship=original_session.relationship,
            strategy_name=original_session.strategy_name,
            workspace_dir=str(self.store.workspace_dir(f"{original_session.session_id}_replay")),
            hidden_state=self.state_engine.initialize(package.person_core.person_id, package.state_model),
            memory_graph=deepcopy(package.memory_graph),
            memory_edges=deepcopy(package.memory_edges),
        )
        self.store.save_session(replay_session)
        turn_summaries = original_session.turn_summaries[: max_prompts or len(original_session.turn_summaries)]
        if not turn_summaries:
            prompts = original_session.prompts[: max_prompts or len(original_session.prompts)]
            turn_summaries = [
                SessionTurnSummary(
                    prompt=prompt,
                    visible_output="",
                    mode="respond" if original_session.mode == "respond" else "simulate",
                    relationship=original_session.relationship,
                    strategy_name=original_session.strategy_name,
                    hidden_state=deepcopy(original_session.hidden_state),
                )
                for prompt in prompts
            ]

        deltas: list[ReplayTurnDelta] = []
        for turn_index, summary in enumerate(turn_summaries, start=1):
            step_budget = 1 if summary.mode == "respond" else self.config.runtime.default_steps
            trace, final_state, visible_output = self._run_loop(
                package=deepcopy(package),
                session=replay_session,
                prompt=summary.prompt,
                relationship=summary.relationship,
                max_steps=step_budget,
                strategy_name=summary.strategy_name,
            )
            similarity = self._text_similarity(summary.visible_output, visible_output)
            hidden_delta = self._hidden_state_delta(summary.hidden_state, final_state)
            notes = []
            if similarity < 0.45:
                notes.append("Replay diverged materially from the original visible behavior.")
            if hidden_delta > 0.25:
                notes.append("Hidden-state replay drift exceeded the preferred threshold.")
            deltas.append(
                ReplayTurnDelta(
                    turn_index=turn_index,
                    prompt=summary.prompt,
                    original_output=summary.visible_output,
                    replay_output=visible_output,
                    output_similarity=similarity,
                    hidden_state_delta=hidden_delta,
                    notes=notes,
                )
            )

        average_similarity = clamp(sum(item.output_similarity for item in deltas) / max(1, len(deltas)))
        average_hidden_delta = clamp(sum(item.hidden_state_delta for item in deltas) / max(1, len(deltas)))
        stability_score = clamp(average_similarity * 0.65 + (1.0 - average_hidden_delta) * 0.35)
        report = SessionReplayReport(
            person_id=original_session.person_id,
            source_session_id=original_session.session_id,
            replay_session_id=replay_session.session_id,
            prompts_replayed=len(deltas),
            average_output_similarity=average_similarity,
            average_hidden_state_delta=average_hidden_delta,
            stability_score=stability_score,
            drift_risk=clamp(1.0 - stability_score),
            turn_deltas=deltas,
            summary=self._replay_summary(original_session, deltas, stability_score),
        )
        self.store.save_replay_report(report)
        return report

    def analyze_session(self, session_id: str) -> SessionAnalyticsReport:
        session = self.store.load_session(session_id)
        report = self._build_session_analytics(session)
        self.store.save_session_analytics(report)
        return report

    def get_session_analytics(self, session_id: str) -> SessionAnalyticsReport:
        try:
            return self.store.load_session_analytics(session_id)
        except FileNotFoundError:
            return self.analyze_session(session_id)

    def list_session_analytics(self, person_id: str) -> list[SessionAnalyticsReport]:
        reports = self.store.list_session_analytics(person_id)
        if reports:
            return reports
        generated = []
        for session in self.store.list_sessions_for_person(person_id):
            generated.append(self.analyze_session(session.session_id))
        return generated

    def list_branch_comparisons(self, person_id: str) -> list[BranchComparisonReport]:
        return self.store.list_branch_comparisons(person_id)

    def _run_loop(
        self,
        package: ReplicaPackage,
        session: RuntimeSession,
        prompt: str,
        relationship: str,
        max_steps: int,
        strategy_name: str | None = None,
        strategy_overlay: dict[str, float] | None = None,
    ) -> tuple[list[RuntimeTurnRecord], Any, str]:
        conscious_provider = self.providers.get_for_role("conscious_runtime")
        subconscious_provider = self.providers.get_for_role("subconscious_runtime")
        hidden_state = deepcopy(session.hidden_state)
        trace: list[RuntimeTurnRecord] = []
        visible_output = ""
        recent_events: list[dict[str, float]] = []
        persisted_updates: list[MemoryItem] = []
        persisted_edges: list[MemoryEdge] = []
        session.prompts.append(prompt)
        active_goal = self._ensure_goal(session, prompt)
        relationship_snapshot = self._ensure_relationship_snapshot(session, relationship)

        for step in range(1, max_steps + 1):
            retrieved = self.memory.retrieve(
                session.memory_graph,
                session.memory_edges,
                prompt,
                relationship,
                self.config.runtime.retrieval_top_k,
                self.config.runtime.retrieval_hops,
                package.person_core.person_id,
            )
            appraisal_event = self.subconscious.appraise(package, hidden_state, prompt, relationship, recent_events, strategy_overlay)
            appraisal_event["support_signal"] = max(0.0, relationship_snapshot.support_expectation - relationship_snapshot.strain * 0.4)
            appraisal_event["relationship_trust"] = relationship_snapshot.trust
            hidden_state = self.state_engine.update(hidden_state, package.state_model, appraisal_event, note="subconscious_appraisal")
            felt_state = self.projector.project(hidden_state)
            hidden_reflection = subconscious_provider.hidden_reflection(
                package.person_core.person_id,
                prompt,
                felt_state,
                package.subconscious_dossier.latent_patterns,
                strategy_name,
            )
            hidden_state = self._apply_hidden_reflection(hidden_state, hidden_reflection)
            action = conscious_provider.conscious_action(
                package.person_core.person_id,
                self._build_conscious_prompt(package, prompt, relationship, felt_state, retrieved, active_goal, relationship_snapshot),
                felt_state,
                strategy_name,
            )
            outcome = self.environment.execute(action, prompt, step, strategy_name)
            combined_event = {**appraisal_event, **{k: v for k, v in outcome.items() if isinstance(v, (int, float))}}
            hidden_state = self.state_engine.update(hidden_state, package.state_model, combined_event, note=str(outcome.get("note", "environment_outcome")))
            visible_output = self._render_visible_output(package, action, felt_state, retrieved, outcome)
            memory_updates = self._memory_updates(package.person_core.person_id, action, outcome)
            session.memory_graph.extend(memory_updates)
            update_edges = self._memory_edges_for_updates(package.person_core.person_id, session.memory_graph, memory_updates)
            session.memory_edges.extend(update_edges)
            persisted_updates.extend(memory_updates)
            persisted_edges.extend(update_edges)
            recent_events.append(combined_event)
            active_goal = self._update_goal(active_goal, combined_event, outcome)
            relationship_snapshot = self._update_relationship_snapshot(relationship_snapshot, action, outcome)
            session.relationship_snapshots[relationship] = relationship_snapshot
            trace.append(
                RuntimeTurnRecord(
                    step=step,
                    hidden_reflection=hidden_reflection,
                    hidden_state=deepcopy(hidden_state),
                    felt_state=felt_state,
                    action=action,
                    outcome=outcome,
                    memory_updates=memory_updates,
                )
            )
            if action.action_type == "respond":
                break
            if outcome.get("progress", 0.0) >= 0.2 and step >= 2:
                break

        session.hidden_state = deepcopy(hidden_state)
        session.last_updated_at = utc_now()
        session.turn_summaries.append(
            SessionTurnSummary(
                prompt=prompt,
                visible_output=visible_output,
                mode="respond" if max_steps == 1 else "simulate",
                relationship=relationship,
                strategy_name=strategy_name,
                active_goal=active_goal.summary if active_goal else None,
                trace_steps=len(trace),
                hidden_state=deepcopy(hidden_state),
            )
        )
        self.store.save_session(session)
        self.memory_store.append_memories(package.person_core.person_id, persisted_updates, persisted_edges)
        self.store.save_session_analytics(self._build_session_analytics(session))
        return trace, hidden_state, visible_output

    def _apply_hidden_reflection(self, hidden_state, reflection: HiddenReflection):
        for key, delta in reflection.state_adjustments.items():
            if hasattr(hidden_state, key):
                setattr(hidden_state, key, clamp(getattr(hidden_state, key) + delta))
        hidden_state.history.append({"note": "hidden_reflection", "reflection": reflection.model_dump(mode="json")})
        return hidden_state

    def _render_visible_output(self, package: ReplicaPackage, action: ActionIntent, felt_state, memories, outcome) -> str:
        memory_line = memories[0].summary if memories else "I am relying on my general self-model here."
        outcome_note = outcome.get("note", "I adapted to the moment.")
        return (
            f"{action.message_or_plan} "
            f"{felt_state.felt_state[0]} "
            f"I’m drawing on this memory: {memory_line} "
            f"{outcome_note}"
        )

    def _memory_updates(self, person_id: str, action: ActionIntent, outcome: dict[str, float | str]) -> list[MemoryItem]:
        return [
            MemoryItem(
                person_id=person_id,
                kind="episodic",
                summary=f"{action.action_type} -> {outcome.get('note', 'outcome observed')}",
                salience=clamp(float(outcome.get("progress", 0.1)) + 0.2),
                tags=["runtime", action.action_type],
                participants=[person_id],
            )
        ]

    def _memory_edges_for_updates(self, person_id: str, memory_graph: list[MemoryItem], memory_updates: list[MemoryItem]) -> list[MemoryEdge]:
        edges: list[MemoryEdge] = []
        for update in memory_updates:
            for memory in memory_graph[:-len(memory_updates)]:
                if set(update.tags) & set(memory.tags):
                    edges.append(
                        MemoryEdge(
                            person_id=person_id,
                            source_memory_id=memory.memory_id,
                            target_memory_id=update.memory_id,
                            relation="same_theme",
                            weight=0.5,
                        )
                    )
                    break
        return edges

    def _build_conscious_prompt(self, package: ReplicaPackage, prompt: str, relationship: str, felt_state, memories, active_goal: GoalFrame | None, relationship_snapshot: RelationshipSnapshot) -> str:
        self_view = " ".join(package.conscious_self_view.self_view_lines[:2])
        perceived_strengths = ", ".join(package.conscious_self_view.perceived_strengths[:3])
        memory_lines = " | ".join(memory.summary for memory in memories[:3])
        goal_line = active_goal.summary if active_goal else "Make a coherent next move."
        relationship_line = (
            f"trust={relationship_snapshot.trust:.2f}, strain={relationship_snapshot.strain:.2f}, "
            f"support={relationship_snapshot.support_expectation:.2f}"
        )
        return (
            f"Who you are: {self_view}\n"
            f"Relationship context: {relationship}\n"
            f"Relationship climate: {relationship_line}\n"
            f"Active goal: {goal_line}\n"
            f"Perceived strengths: {perceived_strengths}\n"
            f"How you feel: {' '.join(felt_state.felt_state[:3])}\n"
            f"Relevant memories: {memory_lines}\n"
            f"Task or prompt: {prompt}\n"
            f"Stay in first person and do not mention hidden dossier data.\n"
        )

    def _get_or_create_session(self, package: ReplicaPackage, mode: str, relationship: str, session_id: str | None) -> RuntimeSession:
        if session_id:
            return self.store.load_session(session_id)
        hidden_state = self.state_engine.initialize(package.person_core.person_id, package.state_model)
        session = RuntimeSession(
            person_id=package.person_core.person_id,
            mode=mode,
            relationship=relationship,
            workspace_dir=None,
            hidden_state=hidden_state,
            memory_graph=deepcopy(package.memory_graph),
            memory_edges=deepcopy(package.memory_edges),
        )
        session.workspace_dir = str(self.store.workspace_dir(session.session_id))
        self.store.materialize_bootstrap(package.person_core.person_id, Path(session.workspace_dir))
        self.store.save_session(session)
        return session

    def _create_branch_session(self, base_session: RuntimeSession, package: ReplicaPackage, relationship: str, strategy_name: str) -> RuntimeSession:
        branch_id = f"branch_{strategy_name}"
        session = RuntimeSession(
            person_id=package.person_core.person_id,
            mode="branches",
            relationship=relationship,
            strategy_name=strategy_name,
            branch_id=branch_id,
            workspace_dir=str(self.store.workspace_dir(base_session.session_id, branch_id)),
            hidden_state=deepcopy(base_session.hidden_state),
            memory_graph=deepcopy(base_session.memory_graph),
            memory_edges=deepcopy(base_session.memory_edges),
        )
        self.store.materialize_bootstrap(package.person_core.person_id, Path(session.workspace_dir))
        self.store.save_session(session)
        return session

    def get_session(self, session_id: str) -> RuntimeSession:
        return self.store.load_session(session_id)

    def list_sessions(self, person_id: str) -> list[RuntimeSession]:
        return self.store.list_sessions_for_person(person_id)

    def _score_branch(self, trace: list[RuntimeTurnRecord], final_state, overlay: dict[str, float]) -> float:
        progress = sum(float(turn.outcome.get("progress", 0.0)) for turn in trace)
        reliability = 1.0 - sum(float(turn.outcome.get("failure_signal", 0.0)) for turn in trace)
        burnout_cost = final_state.burnout
        strategic_fit = 0.5 + overlay.get("visible_progress_reward", 0.0) * 0.2 - overlay.get("risk_suppression", 0.0) * 0.05
        return clamp(0.3 * progress + 0.25 * reliability + 0.2 * final_state.confidence + 0.15 * strategic_fit + 0.1 * final_state.morale - 0.15 * burnout_cost)

    def _ensure_goal(self, session: RuntimeSession, prompt: str) -> GoalFrame:
        active = next((goal for goal in session.goals if goal.status == "active"), None)
        if active:
            return active
        summary = prompt.split("\n", 1)[0].strip()[:180]
        goal = GoalFrame(summary=summary, source_prompt=prompt, priority=0.65 if any(word in prompt.lower() for word in ["deadline", "urgent", "today"]) else 0.5)
        session.goals.append(goal)
        return goal

    def _update_goal(self, goal: GoalFrame, event: dict[str, float], outcome: dict[str, float | str]) -> GoalFrame:
        goal.progress = clamp(goal.progress + float(event.get("progress", 0.0)) + float(event.get("progress_relief", 0.0)) * 0.3)
        if goal.progress >= 0.7:
            goal.status = "completed"
        elif float(event.get("task_switch_cost", 0.0)) > 0.1:
            goal.priority = clamp(goal.priority - 0.04)
        else:
            goal.priority = clamp(goal.priority + float(event.get("meaning_alignment", 0.0)) * 0.05)
        return goal

    def _ensure_relationship_snapshot(self, session: RuntimeSession, relationship: str) -> RelationshipSnapshot:
        snapshot = session.relationship_snapshots.get(relationship)
        if snapshot:
            return snapshot
        baseline_support = 0.62 if relationship in {"peer", "mentor"} else 0.45
        baseline_strain = 0.35 if relationship in {"manager", "customer", "critic"} else 0.22
        snapshot = RelationshipSnapshot(
            relationship=relationship,
            trust=0.58 if relationship in {"peer", "mentor"} else 0.48,
            strain=baseline_strain,
            familiarity=0.55 if relationship in {"peer", "manager"} else 0.42,
            support_expectation=baseline_support,
        )
        session.relationship_snapshots[relationship] = snapshot
        return snapshot

    def _update_relationship_snapshot(
        self,
        snapshot: RelationshipSnapshot,
        action: ActionIntent,
        outcome: dict[str, float | str],
    ) -> RelationshipSnapshot:
        snapshot.trust = clamp(snapshot.trust + float(outcome.get("help_seek_signal", 0.0)) * 0.08 + float(outcome.get("success_signal", 0.0)) * 0.03)
        snapshot.strain = clamp(snapshot.strain + float(outcome.get("failure_signal", 0.0)) * 0.08 + float(outcome.get("status_risk", 0.0)) * 0.04 - float(outcome.get("help_seek_signal", 0.0)) * 0.03)
        snapshot.support_expectation = clamp(snapshot.support_expectation + float(outcome.get("help_seek_signal", 0.0)) * 0.1 - float(outcome.get("task_switch_cost", 0.0)) * 0.02)
        if action.action_type == "ask_question":
            snapshot.history_notes.append("Asked for help or clarification.")
        elif action.action_type == "respond":
            snapshot.history_notes.append("Responded directly in the relationship context.")
        snapshot.history_notes = snapshot.history_notes[-6:]
        return snapshot

    def _hidden_state_delta(self, original: HiddenStateLedger, replayed: HiddenStateLedger) -> float:
        tracked = [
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
        ]
        delta = 0.0
        for field in tracked:
            delta += abs(getattr(original, field) - getattr(replayed, field))
        return clamp(delta / len(tracked))

    def _text_similarity(self, left: str, right: str) -> float:
        left_words = set(left.lower().split())
        right_words = set(right.lower().split())
        if not left_words or not right_words:
            return 0.0
        return clamp(len(left_words & right_words) / len(left_words | right_words))

    def _replay_summary(self, session: RuntimeSession, deltas: list[ReplayTurnDelta], stability_score: float) -> list[str]:
        summary = [
            f"Replayed {len(deltas)} prompt(s) from session {session.session_id} for {session.person_id}.",
            f"Observed replay stability score {stability_score:.2f} across visible behavior and hidden-state drift.",
        ]
        if any(delta.hidden_state_delta > 0.25 for delta in deltas):
            summary.append("Hidden-state drift crossed the preferred threshold on at least one replayed turn.")
        if any(delta.output_similarity < 0.45 for delta in deltas):
            summary.append("At least one replayed visible output diverged materially from the original turn.")
        return summary

    def _build_session_analytics(self, session: RuntimeSession) -> SessionAnalyticsReport:
        state_snapshots = [turn.hidden_state for turn in session.turn_summaries]
        if not state_snapshots:
            state_snapshots = [session.hidden_state]
        average_stress = clamp(sum(state.stress for state in state_snapshots) / len(state_snapshots))
        peak_stress = clamp(max(state.stress for state in state_snapshots))
        average_confidence = clamp(sum(state.confidence for state in state_snapshots) / len(state_snapshots))
        burnout_load = clamp(sum(state.burnout for state in state_snapshots) / len(state_snapshots))
        completed_goals = [goal.summary for goal in session.goals if goal.status == "completed"]
        active_goals = [goal.summary for goal in session.goals if goal.status == "active"]
        goal_completion_ratio = clamp(len(completed_goals) / max(1, len(session.goals)))
        relationship_drift = {
            relationship: clamp(abs(snapshot.trust - 0.55) + abs(snapshot.strain - 0.25))
            for relationship, snapshot in session.relationship_snapshots.items()
        }
        interruption_events = 0.0
        blocker_events = 0.0
        help_seeking_events = 0.0
        event_count = 0
        for entry in session.hidden_state.history:
            event = entry.get("event")
            if not isinstance(event, dict):
                continue
            interruption_events += float(event.get("interruption_cost", 0.0))
            blocker_events += float(event.get("blocker_pressure", 0.0))
            help_seeking_events += float(event.get("help_seek_signal", 0.0))
            event_count += 1
        trajectory_notes = [
            f"Session accumulated {len(session.prompts)} prompt(s) and {len(session.turn_summaries)} summarized turn(s).",
            f"Average stress {average_stress:.2f}, peak stress {peak_stress:.2f}, average confidence {average_confidence:.2f}.",
        ]
        if peak_stress > 0.8:
            trajectory_notes.append("Stress reached a high-intensity range during this session.")
        if burnout_load > 0.45:
            trajectory_notes.append("Burnout load suggests the session is accumulating meaningful strain.")
        if any(drift > 0.2 for drift in relationship_drift.values()):
            trajectory_notes.append("Relationship dynamics drifted materially from baseline during this session.")
        return SessionAnalyticsReport(
            person_id=session.person_id,
            session_id=session.session_id,
            mode=session.mode,
            prompts_count=len(session.prompts),
            turn_count=len(session.turn_summaries),
            average_stress=average_stress,
            peak_stress=peak_stress,
            average_confidence=average_confidence,
            burnout_load=burnout_load,
            goal_completion_ratio=goal_completion_ratio,
            active_goals=active_goals,
            completed_goals=completed_goals,
            relationship_drift=relationship_drift,
            interruption_load=clamp(interruption_events / max(1, event_count)),
            blocker_load=clamp(blocker_events / max(1, event_count)),
            help_seeking_rate=clamp(help_seeking_events / max(1, event_count)),
            trajectory_notes=trajectory_notes,
        )

    def _build_branch_comparison(
        self,
        person_id: str,
        source_session_id: str | None,
        task: str,
        relationship: str,
        outcomes: list[BranchOutcome],
    ) -> BranchComparisonReport:
        ranked = sorted(outcomes, key=lambda item: item.score, reverse=True)
        best = ranked[0]
        worst = ranked[-1]
        branches = []
        for outcome in ranked:
            runtime = outcome.runtime
            notes = []
            if runtime.trace:
                notes.append(str(runtime.trace[-1].outcome.get("note", "Completed branch trace.")))
            if runtime.hidden_state.stress > 0.75:
                notes.append("Ended with elevated stress.")
            if runtime.hidden_state.burnout > 0.45:
                notes.append("Ended with elevated burnout.")
            branches.append(
                BranchComparisonItem(
                    branch_id=outcome.branch_id,
                    strategy_name=outcome.strategy_name,
                    score=outcome.score,
                    visible_output=runtime.visible_output,
                    final_stress=runtime.hidden_state.stress,
                    final_confidence=runtime.hidden_state.confidence,
                    final_burnout=runtime.hidden_state.burnout,
                    key_notes=notes,
                )
            )
        divergence_summary = [
            f"Best strategy was {best.strategy_name} with score {best.score:.2f}.",
            f"Score spread across {len(outcomes)} branches was {max(0.0, best.score - worst.score):.2f}.",
        ]
        if any(branch.final_stress > 0.75 for branch in branches):
            divergence_summary.append("At least one branch finished under high stress.")
        if any(branch.final_burnout > 0.45 for branch in branches):
            divergence_summary.append("At least one branch accumulated elevated burnout.")
        return BranchComparisonReport(
            person_id=person_id,
            source_session_id=source_session_id,
            task=task,
            relationship=relationship,
            best_strategy=best.strategy_name,
            score_spread=clamp(best.score - worst.score),
            branch_count=len(outcomes),
            winner_margin=clamp(best.score - ranked[1].score if len(ranked) > 1 else best.score),
            divergence_summary=divergence_summary,
            branches=branches,
        )

    def _save_runtime_trace(self, person_id: str, mode: str, payload, request_payload: dict[str, Any]) -> None:
        runs_dir = self.store.replica_dir(person_id) / "runs"
        run_index = len(list(runs_dir.glob("*"))) + 1
        run_dir = runs_dir / f"{mode}_{run_index:03d}"
        self.store.save_artifact(run_dir, "request.json", request_payload)
        self.store.save_artifact(run_dir, "result.json", payload)
