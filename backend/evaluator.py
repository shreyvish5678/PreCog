from __future__ import annotations

from backend.config import DEFAULT_CONFIG
from backend.providers import ProviderRouter
from backend.runtime.simulator import ReplicaRuntimeService
from backend.schemas import EvaluationCalibration, EvaluationReport, EvidenceSpan, ReplicaPackage, SessionReplayReport
from backend.storage import LocalJsonStore
from backend.utils import clamp, read_json


def lexical_overlap(a: str, b: str) -> float:
    a_words = set(a.lower().split())
    b_words = set(b.lower().split())
    if not a_words or not b_words:
        return 0.0
    return len(a_words & b_words) / len(a_words | b_words)


class EvaluatorService:
    def __init__(self, store: LocalJsonStore | None = None) -> None:
        self.store = store or LocalJsonStore()
        self.config = getattr(self.store, "config", DEFAULT_CONFIG)
        self.providers = ProviderRouter(self.config)

    def evaluate(self, person_id: str) -> EvaluationReport:
        package = self.store.load_replica_package(person_id)
        runtime_dir = self.store.replica_dir(person_id) / "runs"
        traces = []
        if runtime_dir.exists():
            for path in sorted(runtime_dir.glob("*/result.json")):
                traces.append(read_json(path))
        sessions = [
            session
            for session in self.store.list_sessions_for_person(person_id)
            if session.mode in {"respond", "simulate", "branches"} and session.prompts
        ]
        analytics = [self.store.load_session_analytics(session.session_id) for session in sessions if (self.store.session_dir(session.session_id) / "analytics.json").exists()]
        held_out_similarity, judge_notes, judge_breakdown, disagreement_notes = self._held_out_similarity(package)
        relationship_realism = self._relationship_realism(package)
        state_consistency = self._state_consistency(traces)
        branch_realism = self._branch_realism(traces)
        replay_reports = self._replay_reports(person_id, sessions)
        replay_stability = self._replay_stability(replay_reports)
        judge_disagreement = judge_breakdown.get("judge_disagreement", 0.0)
        calibration = self._calibration(package, held_out_similarity, replay_stability, judge_breakdown)
        human_judge_proxy = self._human_judge_proxy(package, held_out_similarity, state_consistency, replay_stability, judge_notes)
        overall = clamp(
            0.22 * held_out_similarity
            + 0.18 * relationship_realism
            + 0.16 * state_consistency
            + 0.12 * branch_realism
            + 0.16 * replay_stability
            + 0.16 * human_judge_proxy
            - 0.08 * judge_disagreement
        )
        report = EvaluationReport(
            replica_id=person_id,
            held_out_similarity=held_out_similarity,
            relationship_realism=relationship_realism,
            state_consistency=state_consistency,
            branch_realism=branch_realism,
            replay_stability=replay_stability,
            judge_disagreement=judge_disagreement,
            human_judge_proxy=human_judge_proxy,
            overall_score=overall,
            ensemble_breakdown={
                **judge_breakdown,
                "relationship_realism": relationship_realism,
                "state_consistency": state_consistency,
                "branch_realism": branch_realism,
                "replay_stability": replay_stability,
                "human_judge_proxy": human_judge_proxy,
            },
            calibration=calibration,
            replay_reports=replay_reports,
            disagreement_notes=disagreement_notes + self._analytics_notes(analytics),
            strengths=self._strengths(package, overall, calibration),
            risks=self._risks(package, overall, calibration, replay_stability, judge_disagreement, analytics),
            evidence=self._evidence(package),
            judge_notes=judge_notes,
        )
        self.store.save_evaluation(report)
        self.store.save_artifact(self.store.replica_dir(person_id), "evaluation_report.json", report)
        return report

    def _held_out_similarity(self, package: ReplicaPackage) -> tuple[float, list[str], dict[str, float], list[str]]:
        if not package.held_out_examples:
            style_text = " ".join(package.style_profile.favorite_patterns)
            memory_text = " ".join(memory.summary for memory in package.memory_graph[:3])
            self_text = " ".join(package.conscious_self_view.self_view_lines)
            fallback = clamp(0.35 + lexical_overlap(style_text, memory_text) * 0.4 + lexical_overlap(self_text, memory_text) * 0.25)
            return (
                fallback,
                ["No held-out examples were available; used lexical fallback."],
                {"primary_judge": fallback, "lexical_judge": fallback, "judge_disagreement": 0.0, "high_confidence_bucket": fallback},
                ["Judge disagreement unavailable because held-out examples were missing."],
            )
        runtime = ReplicaRuntimeService(self.store)
        judge = self.providers.get_for_role("evaluator")
        heuristic_judge = self.providers.get("heuristic")
        scores = []
        primary_scores = []
        lexical_scores = []
        disagreement_scores = []
        notes = []
        disagreement_notes = []
        per_example_scores = []
        for example in package.held_out_examples:
            runtime_response = runtime.respond(
                package.person_core.person_id,
                runtime_response_request(example),
            )
            primary_score = judge.judge_similarity(example.expected_response, runtime_response.visible_output, example.prompt_context)
            lexical_score = heuristic_judge.judge_similarity(example.expected_response, runtime_response.visible_output, example.prompt_context)
            score = clamp((primary_score * 0.7) + (lexical_score * 0.3))
            scores.append(score)
            primary_scores.append(primary_score)
            lexical_scores.append(lexical_score)
            disagreement = abs(primary_score - lexical_score)
            disagreement_scores.append(disagreement)
            per_example_scores.append((score, disagreement))
            notes.append(
                f"Held-out example scored {score:.2f} for relationship={example.relationship} "
                f"(primary={primary_score:.2f}, lexical={lexical_score:.2f})."
            )
            if disagreement > 0.2:
                disagreement_notes.append(
                    f"Judge disagreement reached {disagreement:.2f} on relationship={example.relationship}, suggesting weaker evaluator consensus."
                )
        return (
            clamp(sum(scores) / max(1, len(scores))),
            notes,
            {
                "primary_judge": clamp(sum(primary_scores) / max(1, len(primary_scores))),
                "lexical_judge": clamp(sum(lexical_scores) / max(1, len(lexical_scores))),
                "judge_disagreement": clamp(sum(disagreement_scores) / max(1, len(disagreement_scores))),
                "high_confidence_bucket": clamp(sum(score for score, disagreement in per_example_scores if disagreement <= 0.15) / max(1, len([1 for _, disagreement in per_example_scores if disagreement <= 0.15]))),
                "low_confidence_bucket": clamp(sum(score for score, disagreement in per_example_scores if disagreement > 0.15) / max(1, len([1 for _, disagreement in per_example_scores if disagreement > 0.15]))),
            },
            disagreement_notes or ["Judge disagreement stayed within the preferred range across held-out examples."],
        )

    def _relationship_realism(self, package: ReplicaPackage) -> float:
        if not package.relationship_adapters.adapters:
            return 0.35
        diversity = min(1.0, len(package.relationship_adapters.adapters) / 4)
        average_confidence = 0.0
        scores = 0
        for metrics in package.relationship_adapters.adapters.values():
            for trait in metrics.values():
                average_confidence += trait.confidence
                scores += 1
        average_confidence = average_confidence / max(1, scores)
        return clamp(0.4 + diversity * 0.35 + average_confidence * 0.25)

    def _state_consistency(self, traces) -> float:
        if not traces:
            return 0.45
        scored = []
        for trace in traces:
            if isinstance(trace, dict) and "trace" in trace and trace["trace"]:
                hidden_states = [turn["hidden_state"] for turn in trace["trace"]]
                stress_values = [state["stress"] for state in hidden_states]
                consistency = 1.0 - min(1.0, max(stress_values) - min(stress_values))
                scored.append(consistency)
        return clamp(sum(scored) / max(1, len(scored)))

    def _branch_realism(self, traces) -> float:
        branch_traces = [trace for trace in traces if isinstance(trace, list)]
        if not branch_traces:
            return 0.4
        divergence = 0.0
        count = 0
        for branch_set in branch_traces:
            scores = [branch["score"] for branch in branch_set]
            if len(scores) > 1:
                divergence += min(1.0, max(scores) - min(scores) + 0.2)
                count += 1
        return clamp(divergence / max(1, count))

    def _human_judge_proxy(
        self,
        package: ReplicaPackage,
        held_out_similarity: float,
        state_consistency: float,
        replay_stability: float,
        judge_notes: list[str],
    ) -> float:
        contradiction_penalty = min(0.25, len(package.person_core.contradictions) * 0.05)
        note_bonus = min(0.1, len(judge_notes) * 0.01)
        return clamp(0.35 + held_out_similarity * 0.22 + state_consistency * 0.2 + replay_stability * 0.18 + note_bonus - contradiction_penalty)

    def _replay_reports(self, person_id: str, sessions) -> list[SessionReplayReport]:
        runtime = ReplicaRuntimeService(self.store)
        reports: list[SessionReplayReport] = []
        for session in sessions[-2:]:
            reports.append(runtime.replay_session(session.session_id, max_prompts=min(3, len(session.prompts))))
        return reports

    def _replay_stability(self, replay_reports: list[SessionReplayReport]) -> float:
        if not replay_reports:
            return 0.45
        return clamp(sum(report.stability_score for report in replay_reports) / len(replay_reports))

    def _calibration(self, package: ReplicaPackage, held_out_similarity: float, replay_stability: float, judge_breakdown: dict[str, float]) -> EvaluationCalibration:
        evidence_density = clamp(len(package.evidence_index) / max(4, len(package.memory_graph)))
        memory_depth = clamp(min(1.0, len(package.memory_graph) / 10) * 0.6 + min(1.0, len(package.memory_edges) / 12) * 0.4)
        contradiction_pressure = clamp(len(package.person_core.contradictions) * 0.18)
        confidence_samples = [entry.confidence for entry in package.evidence_index]
        average_confidence = sum(confidence_samples) / max(1, len(confidence_samples))
        confidence_calibration = clamp(1.0 - abs(average_confidence - ((held_out_similarity + replay_stability) / 2)))
        judge_disagreement = judge_breakdown.get("judge_disagreement", 0.0)
        calibration_curve = {
            "low_confidence_eval_band": judge_breakdown.get("low_confidence_bucket", held_out_similarity),
            "high_confidence_eval_band": judge_breakdown.get("high_confidence_bucket", held_out_similarity),
            "replay_band": replay_stability,
        }
        notes = [
            f"Held-out count: {len(package.held_out_examples)}.",
            f"Evidence density calibrated at {evidence_density:.2f}.",
            f"Replay stability calibrated at {replay_stability:.2f}.",
        ]
        if judge_disagreement > 0.15:
            notes.append("Judge disagreement is high enough that evaluator certainty should be discounted.")
        if contradiction_pressure > 0.3:
            notes.append("Contradictions remain active enough that strong inner-life claims should stay qualified.")
        return EvaluationCalibration(
            held_out_count=len(package.held_out_examples),
            evidence_density=evidence_density,
            memory_depth=memory_depth,
            contradiction_pressure=contradiction_pressure,
            replay_stability=replay_stability,
            confidence_calibration=confidence_calibration,
            judge_disagreement=judge_disagreement,
            calibration_curve=calibration_curve,
            notes=notes,
        )

    def _strengths(self, package: ReplicaPackage, overall: float, calibration: EvaluationCalibration) -> list[str]:
        strengths = [
            "Maintains conscious/subconscious separation.",
            "Stores provenance-bearing evidence and confidence fields.",
        ]
        if calibration.replay_stability >= 0.55:
            strengths.append("Replayed sessions stay reasonably stable across visible behavior and hidden-state drift.")
        if overall > 0.6:
            strengths.append("Shows promising behavioral realism across multiple axes.")
        return strengths

    def _analytics_notes(self, analytics) -> list[str]:
        if not analytics:
            return []
        average_peak_stress = sum(report.peak_stress for report in analytics) / len(analytics)
        average_burnout = sum(report.burnout_load for report in analytics) / len(analytics)
        notes = [
            f"Session analytics show average peak stress {average_peak_stress:.2f} and burnout load {average_burnout:.2f}."
        ]
        if any(report.relationship_drift for report in analytics):
            notes.append("Relationship drift is now tracked across session analytics.")
        return notes

    def _risks(self, package: ReplicaPackage, overall: float, calibration: EvaluationCalibration, replay_stability: float, judge_disagreement: float, analytics) -> list[str]:
        risks = []
        if overall < 0.55:
            risks.append("Overall realism remains heuristic-heavy and needs stronger model-backed synthesis.")
        if len(package.held_out_examples) < 2:
            risks.append("Low held-out coverage weakens evaluation confidence.")
        if len(package.evidence_index) < 4:
            risks.append("Low-data subject or sparse evidence index narrows what can be claimed confidently.")
        if not package.person_core.fears:
            risks.append("Inner-life inference is sparse; fear structure may be under-modeled.")
        if len(package.memory_graph) < 3:
            risks.append("Memory graph is still shallow and may limit long-run realism.")
        if package.person_core.contradictions:
            risks.append("Contradictions are preserved, but multiple hypotheses still need stronger adjudication.")
        if replay_stability < 0.5:
            risks.append("Replay stability is weak, so long-horizon reproducibility remains limited.")
        if calibration.confidence_calibration < 0.45:
            risks.append("Evidence confidence appears miscalibrated against replay and held-out behavior.")
        if judge_disagreement > 0.18:
            risks.append("Evaluator judges disagree materially, so some realism conclusions remain unstable.")
        if analytics:
            average_peak_stress = sum(report.peak_stress for report in analytics) / len(analytics)
            average_burnout = sum(report.burnout_load for report in analytics) / len(analytics)
            if average_peak_stress > 0.85:
                risks.append("Session analytics indicate repeated high-stress trajectories that may dominate behavior too strongly.")
            if average_burnout > 0.5:
                risks.append("Session analytics show elevated burnout load across runs.")
        return risks

    def _evidence(self, package: ReplicaPackage) -> list[EvidenceSpan]:
        evidence = []
        for memory in package.memory_graph[:3]:
            evidence.extend(memory.evidence)
        return evidence[:5]


def runtime_response_request(example):
    from backend.schemas import RespondRequest

    prompt = f"{example.prompt_context}\nHow would you respond next?"
    return RespondRequest(prompt=prompt, relationship=example.relationship)
