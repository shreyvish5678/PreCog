from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from backend.api import create_app
from backend.compiler.dossier_service import DossierCompilerService
from backend.compiler.rocketride import RocketRideCorpusAdapter
from backend.compiler.service import CorpusCompilerService
from backend.config import AppConfig
from backend.evaluator import EvaluatorService
from backend.providers import ProviderRouter
from backend.runtime.orchestrator import DossierOrchestratorService
from backend.runtime.simulator import ReplicaRuntimeService
from backend.schemas import (
    BackendStatus,
    BranchSimulationRequest,
    CompileCorpusRequest,
    CorpusCreateRequest,
    DossierCompileRequest,
    FeltStatePacket,
    OrchestrationRequest,
    RocketRideConfig,
    RocketRideCorpusResult,
    RocketRidePersonContext,
    RespondRequest,
    SandboxActionAttempt,
    SimulateRequest,
    TaskFitRequest,
)
from backend.storage import LocalJsonStore

try:
    from fastapi.testclient import TestClient
except Exception:  # pragma: no cover - optional dependency path
    TestClient = None


class ReplicaSystemTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.corpus_dir = self.root / "user_data"
        self.corpus_dir.mkdir(parents=True, exist_ok=True)
        self.persons_dir = self.root / "persons"
        self.persons_dir.mkdir(parents=True, exist_ok=True)
        dataset = [
            {
                "author": "Alice",
                "content": "We need to ship this quickly, but I remember last time rushing caused bugs.",
                "timestamp": "2026-03-22T09:00:00Z",
                "recipient": "Bob",
                "channel": "work",
                "relationship": "peer",
            },
            {
                "author": "Bob",
                "content": "I agree, but the deadline is real and we need a clear plan.",
                "timestamp": "2026-03-22T09:01:00Z",
                "recipient": "Alice",
                "channel": "work",
                "relationship": "peer",
            },
            {
                "author": "Alice",
                "content": "I want visible progress and I get worried when ambiguity slows us down.",
                "timestamp": "2026-03-22T09:02:00Z",
                "recipient": "Bob",
                "channel": "work",
                "relationship": "peer",
            },
            {
                "author": "Alice",
                "content": "Maybe we cut scope and do the smallest working version today.",
                "timestamp": "2026-03-22T09:03:00Z",
                "recipient": "Bob",
                "channel": "work",
                "relationship": "peer",
            },
            {
                "author": "Bob",
                "content": "That sounds right. Alice should decide the first slice.",
                "timestamp": "2026-03-22T09:04:00Z",
                "recipient": "Alice",
                "channel": "work",
                "relationship": "peer",
            },
            {
                "author": "Alice",
                "content": "I can do that, but I am not sure yet where the biggest blocker is.",
                "timestamp": "2026-03-22T09:05:00Z",
                "recipient": "Bob",
                "channel": "work",
                "relationship": "peer",
            },
        ]
        (self.corpus_dir / "chat.jsonl").write_text(
            "\n".join(json.dumps(item) for item in dataset),
            encoding="utf-8",
        )
        interviews = self.corpus_dir / "interviews"
        interviews.mkdir(exist_ok=True)
        (interviews / "Alice.txt").write_text(
            "Q: What do you care about most at work?\nA: Speed matters, but I hate losing quality.\n\nQ: What trips you up?\nA: Ambiguity and getting blocked for too long.\n",
            encoding="utf-8",
        )
        tickets = self.corpus_dir / "tickets"
        tickets.mkdir(exist_ok=True)
        (tickets / "ticket1.md").write_text(
            "# Runtime API\nImplement the first runtime API. Keep it small and visible.\n\n## Risk\nOverengineering before proof.\n",
            encoding="utf-8",
        )
        commits = self.corpus_dir / "commits"
        commits.mkdir(exist_ok=True)
        (commits / "commit1.json").write_text(
            json.dumps(
                {
                    "author": "Alice",
                    "title": "Fix runtime session drift in replay path",
                    "description": "Add replay stability checks and tighten state updates.",
                    "diff_summary": "Touches evaluator and simulator to reduce drift.",
                    "files_changed": ["backend/evaluator.py", "backend/runtime/simulator.py"],
                    "labels": ["bugfix", "runtime"],
                }
            ),
            encoding="utf-8",
        )
        transcripts = self.corpus_dir / "transcripts"
        transcripts.mkdir(exist_ok=True)
        (transcripts / "sync.txt").write_text(
            "[00:01] Alice: We should align on the smallest slice and avoid rushing hidden complexity.\n"
            "[00:03] Bob: Agreed, what do you need from me?\n"
            "[00:04] Alice: Feedback on the API and a quick review would help.\n",
            encoding="utf-8",
        )
        emails = self.corpus_dir / "emails"
        emails.mkdir(exist_ok=True)
        (emails / "note1.txt").write_text(
            "From: Alice\nTo: Bob\nSubject: Runtime follow-up\nDate: 2026-03-22T09:06:00Z\n\n"
            "I want to follow up on the API review and keep the first slice small.\n",
            encoding="utf-8",
        )
        reviews = self.corpus_dir / "reviews"
        reviews.mkdir(exist_ok=True)
        (reviews / "review1.txt").write_text(
            "Reviewer: Please tighten the replay logic and reduce session drift.\n"
            "Alice: I can do that and keep the visible output stable.\n",
            encoding="utf-8",
        )
        self._write_dossier(
            "Builder",
            {
                "IDENTITY.md": "Builder is technical, systems-oriented, and happiest when turning ambiguity into a concrete loop.",
                "VALUES.md": "Speed, substance, shipping, technical quality, and visible progress matter a lot.",
                "GOALS.md": "Build fast technical prototypes, ship demos, and close loops under pressure.",
                "FEARS.md": "Failure, wasted time, and looking unserious are major fears.",
                "MOTIVATIONS.md": "Momentum, urgency, proving capability, and building real systems.",
                "CONSTRAINTS.md": "Can overfocus on the technical side and delay asking for help.",
                "DECISION_STYLE.md": "Cuts scope aggressively, prefers MVPs, and debugs quickly.",
                "RELATIONSHIPS.md": "Works well with peers, collaborative when needed, but leads with technical execution.",
                "COMMUNICATION_STYLE.md": "Direct, clear, concise, and practical.",
                "CURRENT_STATE.md": "Motivated, fairly high energy, some pressure, low burnout.",
                "MEMORY.md": "- Built websocket prototypes quickly before.\n- Fixed bugs under deadline.\n- Shipped demo slices with minimal polish.",
            },
        )
        self._write_dossier(
            "Marketer",
            {
                "IDENTITY.md": "Marketer is strong at framing, outreach, and making people care.",
                "VALUES.md": "Narrative clarity, social momentum, trust, and external validation matter a lot.",
                "GOALS.md": "Drive distribution, position products, and get users in quickly.",
                "FEARS.md": "Being ignored, launching bland work, and losing momentum.",
                "MOTIVATIONS.md": "Recognition, movement, team energy, and persuasion.",
                "CONSTRAINTS.md": "Can underinvest in technical depth and overindex on surface momentum.",
                "DECISION_STYLE.md": "Moves fast, tests messaging, and pivots framing quickly.",
                "RELATIONSHIPS.md": "Warm, collaborative, and comfortable asking others for help.",
                "COMMUNICATION_STYLE.md": "Persuasive, high-energy, and outreach-oriented.",
                "CURRENT_STATE.md": "High energy, high confidence, moderate stress, low burnout.",
                "MEMORY.md": "- Turned demos into outreach batches before.\n- Got user feedback quickly.\n- Helped position technical builds.",
            },
        )
        self.config = AppConfig.model_validate(
            {
                "storage": {"root_dir": str(self.root / ".replica_data")},
                "chunking": {"target_tokens": 40, "overlap_messages": 2, "min_chunk_messages": 2},
            }
        )
        self.store = LocalJsonStore(self.config)
        self.compiler = CorpusCompilerService(store=self.store, config=self.config)
        self.dossier_compiler = DossierCompilerService(store=self.store, config=self.config)
        self.runtime = ReplicaRuntimeService(store=self.store, config=self.config)
        self.orchestrator = DossierOrchestratorService(store=self.store, config=self.config)
        self.evaluator = EvaluatorService(self.store)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _compile(self):
        corpus = self.compiler.create_corpus(
            CorpusCreateRequest(
                name="team-chat",
                root_path=str(self.corpus_dir),
                description="Synthetic work chat corpus",
            )
        )
        result = self.compiler.compile_corpus(corpus.corpus_id, CompileCorpusRequest())
        return corpus, result

    def _write_dossier(self, name: str, files: dict[str, str]) -> None:
        person_dir = self.persons_dir / name
        person_dir.mkdir(parents=True, exist_ok=True)
        for filename, content in files.items():
            (person_dir / filename).write_text(content, encoding="utf-8")

    def test_compiler_covers_all_messages_and_ranks_people(self) -> None:
        _, result = self._compile()
        self.assertEqual(result.coverage.uncovered_message_ids, [])
        names = [candidate.display_name for candidate in result.persons]
        self.assertIn("Alice", names)
        self.assertIn("Bob", names)
        alice = next(candidate for candidate in result.persons if candidate.display_name == "Alice")
        self.assertGreater(alice.rank_score, 0.0)
        replica_dir = self.store.replica_dir("Alice")
        self.assertTrue((replica_dir / "replica_package.json").exists())
        self.assertTrue((replica_dir / "subconscious_dossier.json").exists())
        self.assertTrue((replica_dir / "conscious_self_view.json").exists())
        self.assertTrue((replica_dir / "evidence_index.json").exists())
        self.assertTrue((replica_dir / "held_out_examples.json").exists())
        self.assertTrue((replica_dir / "synthesis_report.json").exists())
        self.assertTrue((self.store.corpus_dir(result.corpus.corpus_id) / "signal_inventory.json").exists())
        self.assertGreater(self.compiler.memory_store.count_for_person("Alice"), 0)
        person_dir = self.store.person_profile_dir("Alice")
        self.assertTrue((person_dir / "IDENTITY.md").exists())
        self.assertTrue((person_dir / "VALUES.md").exists())
        self.assertTrue((person_dir / "CURRENT_STATE.md").exists())
        identity_text = (person_dir / "IDENTITY.md").read_text(encoding="utf-8")
        self.assertIn("# IDENTITY", identity_text)
        self.assertIn("## Explicit evidence", identity_text)

    def test_runtime_separates_hidden_and_conscious_layers(self) -> None:
        self._compile()
        response = self.runtime.respond("Alice", RespondRequest(prompt="How should we approach the deadline?"))
        self.assertEqual(response.mode, "respond")
        self.assertTrue(response.trace)
        self.assertNotIn("state_schema", response.visible_output)
        self.assertNotIn("hidden_variables", response.visible_output)
        self.assertNotIn("held_out_examples", response.visible_output)
        self.assertGreaterEqual(response.hidden_state.stress, 0.0)
        self.assertTrue(response.trace[0].hidden_reflection.summary)

    def test_compile_corpus_can_merge_rocketride_people_context(self) -> None:
        corpus = self.compiler.create_corpus(
            CorpusCreateRequest(
                name="team-chat",
                root_path=str(self.corpus_dir),
                description="Synthetic work chat corpus",
            )
        )
        rocket_result = RocketRideCorpusResult(
            enabled=True,
            used=True,
            pipeline_path="/tmp/people_context.pipe",
            task_token="rocket_task_123",
            people=[
                RocketRidePersonContext(
                    person_id="alice",
                    display_name="Alice",
                    summary="Alice is read as the execution-heavy technical lead who cuts scope and pushes the smallest viable loop.",
                    strengths=["technical execution", "scope cutting", "debugging under pressure"],
                    risks=["can get tunnel vision under urgency"],
                    relationships=["Bob is most helpful when used as a quick reviewer and sounding board."],
                    deployment_recommendation="Deploy Alice as the primary builder agent for fast technical loops.",
                    confidence=0.82,
                )
            ],
        )
        with patch.object(RocketRideCorpusAdapter, "enrich_corpus", return_value=rocket_result):
            result = self.compiler.compile_corpus(
                corpus.corpus_id,
                CompileCorpusRequest(
                    rocketride=RocketRideConfig(enabled=True, pipeline_path="/tmp/people_context.pipe"),
                ),
            )

        self.assertIsNotNone(result.rocketride)
        assert result.rocketride is not None
        self.assertTrue(result.rocketride.used)
        self.assertTrue((self.store.corpus_dir(corpus.corpus_id) / "rocketride_context.json").exists())
        self.assertTrue((self.store.replica_dir("Alice") / "rocketride_context.json").exists())
        package = self.compiler.load_replica("Alice")
        self.assertTrue(any("stable read on me" in line for line in package.person_core.identity_narrative))
        self.assertTrue(any("technical execution" in item.summary.lower() for item in package.memory_graph))
        self.assertTrue(any("deployment read" in note.lower() for note in package.synthesis_report.research_notes))

    def test_session_persistence_and_resume(self) -> None:
        self._compile()
        first = self.runtime.respond("Alice", RespondRequest(prompt="How should we approach the deadline?"))
        second = self.runtime.respond(
            "Alice",
            RespondRequest(prompt="And what would you do after the first step?", session_id=first.session_id),
        )
        self.assertEqual(first.session_id, second.session_id)
        session = self.runtime.get_session(first.session_id)
        self.assertGreaterEqual(len(session.prompts), 2)
        self.assertGreaterEqual(len(session.memory_graph), 1)
        self.assertGreaterEqual(len(session.turn_summaries), 2)
        self.assertTrue(session.goals)
        self.assertIn("peer", session.relationship_snapshots)

    def test_session_replay_produces_stability_report(self) -> None:
        self._compile()
        first = self.runtime.respond("Alice", RespondRequest(prompt="How should we approach the deadline?"))
        self.runtime.respond(
            "Alice",
            RespondRequest(prompt="What should the first slice be?", session_id=first.session_id),
        )
        replay = self.runtime.replay_session(first.session_id)
        self.assertEqual(replay.source_session_id, first.session_id)
        self.assertGreaterEqual(replay.prompts_replayed, 2)
        self.assertTrue(replay.turn_deltas)
        self.assertGreaterEqual(replay.stability_score, 0.0)
        self.assertTrue((self.store.replica_dir("Alice") / "replays").exists())
        analytics = self.runtime.get_session_analytics(first.session_id)
        self.assertEqual(analytics.session_id, first.session_id)
        self.assertGreaterEqual(analytics.prompts_count, 2)
        self.assertTrue(analytics.trajectory_notes)

    def test_branch_runs_are_isolated_and_evaluation_works(self) -> None:
        self._compile()
        outcomes = self.runtime.branch_simulate(
            "Alice",
            BranchSimulationRequest(
                task="Build the first research prototype under time pressure.",
                overlays={
                    "safe_mvp": {"scope_cut_bias": 0.2, "risk_suppression": 0.3},
                    "speed_first": {"scope_cut_bias": 0.5, "visible_progress_reward": 0.4},
                },
            ),
        )
        self.assertEqual(len(outcomes), 2)
        self.assertNotEqual(outcomes[0].score, outcomes[1].score)
        self.assertNotEqual(outcomes[0].branch_id, outcomes[1].branch_id)
        comparisons = self.runtime.list_branch_comparisons("Alice")
        self.assertTrue(comparisons)
        self.assertGreaterEqual(comparisons[0].branch_count, 2)
        report = self.evaluator.evaluate("Alice")
        self.assertGreaterEqual(report.overall_score, 0.0)
        self.assertLessEqual(report.overall_score, 1.0)
        self.assertTrue((self.store.replica_dir("Alice") / "evaluation_report.json").exists())
        self.assertTrue(report.judge_notes)
        self.assertTrue(report.risks)
        self.assertIn("replay_stability", report.ensemble_breakdown)
        self.assertIn("judge_disagreement", report.ensemble_breakdown)
        self.assertGreaterEqual(report.calibration.replay_stability, 0.0)
        self.assertIn("replay_band", report.calibration.calibration_curve)
        self.assertTrue(report.calibration.notes)
        self.assertTrue(report.replay_reports)
        self.assertTrue(report.disagreement_notes)

    def test_simulation_path_produces_multi_step_trace(self) -> None:
        self._compile()
        response = self.runtime.simulate(
            "Alice",
            SimulateRequest(task="Build the first runtime API and adapt when blockers appear.", max_steps=4),
        )
        self.assertGreaterEqual(len(response.trace), 1)
        self.assertIn("I’m", response.visible_output)
        notes = [turn.outcome["note"] for turn in response.trace]
        self.assertTrue(any(isinstance(note, str) and note for note in notes))

    def test_provider_router_defaults_to_gemini_runtime_with_heuristic_fallback(self) -> None:
        router = ProviderRouter(self.config)
        provider = router.get_for_role("conscious_runtime")
        action = provider.conscious_action(
            "Alice",
            "How should we approach this deadline?",
            FeltStatePacket(felt_state=["supported"], biases=["move fast"], priorities=["stay coherent"]),
            None,
        )
        self.assertIn(action.action_type, {"respond", "plan", "ask_question", "simulate_work"})
        self.assertTrue(action.message_or_plan)

    def test_dossier_orchestration_uses_agentic_stack_and_persists_artifacts(self) -> None:
        compiled = self.dossier_compiler.compile_dossiers(DossierCompileRequest(root_path=str(self.persons_dir)))
        self.assertIn("builder", compiled.compiled_person_ids)
        self.assertIn("marketer", compiled.compiled_person_ids)
        ranking = self.orchestrator.rank_task(
            TaskFitRequest(
                task="Build a websocket loop, make a stable demo, and prepare outreach for the same day in 8 hours.",
                root_path=str(self.persons_dir),
            ),
            root_path=str(self.persons_dir),
        )
        self.assertEqual(ranking.selected_person_id, "builder")

        statuses = [
            BackendStatus(backend="claude", available=True, command="/tmp/claude"),
            BackendStatus(backend="hermes", available=True, command="/tmp/hermes"),
            BackendStatus(backend="python", available=True, command="python3", install_succeeded=True),
        ]

        with patch.object(self.orchestrator, "_ensure_agentic_stack", return_value=statuses):
            with patch.object(self.orchestrator, "_subprocess_action") as mocked_subprocess:
                def planner_side_effect(backend, package, task_profile, sandbox_state, felt_state, memories, strategy_name, workspace_dir):
                    pending = sandbox_state.pending_tasks[0] if sandbox_state.pending_tasks else None
                    if backend == "claude":
                        action = SandboxActionAttempt(
                            action_family="code" if pending and "websocket" in pending else "debug",
                            objective="Lock in the smallest technical slice first.",
                            rationale="Claude pushes the technical core before expansion.",
                            claimed_artifact=pending,
                            risk_level=0.22,
                        )
                    else:
                        action = SandboxActionAttempt(
                            action_family="market" if pending and "market" in pending else "ship",
                            objective="Keep the narrative and shipping path visible.",
                            rationale="Hermes checks external motion and branch survivability.",
                            claimed_artifact=pending,
                            risk_level=0.26,
                        )
                    from backend.runtime.orchestrator import BackendProposal

                    return BackendProposal(backend=backend, action=action, notes=[f"{backend} planned {action.action_family}"])

                mocked_subprocess.side_effect = planner_side_effect
                report = self.orchestrator.orchestrate(
                    OrchestrationRequest(
                        task="Build a websocket loop, make a stable demo, and prepare outreach for the same day in 8 hours.",
                        root_path=str(self.persons_dir),
                        max_branches=2,
                        max_steps=3,
                    )
                )

        self.assertEqual(report.selected_person_id, "builder")
        self.assertIn("claude", report.available_backends)
        self.assertIn("hermes", report.available_backends)
        self.assertTrue(any(status.backend == "hermes" and status.used_in_run for status in report.backend_statuses))
        self.assertTrue(report.candidate_analyses)
        self.assertTrue(report.collaboration_plan)
        self.assertTrue(report.branch_results)
        first_step = report.branch_results[0].steps[0]
        self.assertIn("hermes", first_step.execution_backend)
        self.assertTrue(first_step.backend_notes)
        self.assertTrue(first_step.branch_notes)
        self.assertTrue(report.execution_playbook.ordered_steps)
        orchestration_path = self.store.orchestrations_root() / f"{report.orchestration_id}.json"
        self.assertTrue(orchestration_path.exists())
        snapshot_path = Path(first_step.workspace_snapshot_ref)
        workspace_dir = snapshot_path.parent.parent
        self.assertTrue((workspace_dir / "AGENTS.md").exists())
        self.assertTrue((workspace_dir / "snapshots").exists())
        self.assertTrue((workspace_dir / "branch_trace.json").exists())
        self.assertTrue((workspace_dir / "artifact_ledger.json").exists())

    def test_cli_pipeline_runs_end_to_end(self) -> None:
        output = subprocess.run(
            [
                "python3",
                "-m",
                "backend.cli",
                "--storage-root",
                str(self.root / ".cli_replica_data"),
                "pipeline",
                "--name",
                "cli-corpus",
                "--root-path",
                str(self.corpus_dir),
                "--task",
                "Build the first research prototype under time pressure.",
                "--prompt",
                "How would you handle the deadline?",
                "--target-person",
                "Alice",
            ],
            cwd="/Users/shreyvishen/ProCog/code",
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(output.stdout)
        self.assertEqual(payload["compiled_person_id"], "Alice")
        self.assertIn("evaluation", payload)

    def test_low_data_subject_degrades_risk_flags(self) -> None:
        sparse_dir = self.root / "sparse"
        sparse_dir.mkdir(exist_ok=True)
        (sparse_dir / "chat.jsonl").write_text(
            json.dumps({"author": "Solo", "content": "I need to move fast.", "timestamp": "2026-03-22T09:00:00Z"}),
            encoding="utf-8",
        )
        corpus = self.compiler.create_corpus(CorpusCreateRequest(name="sparse", root_path=str(sparse_dir)))
        self.compiler.compile_corpus(corpus.corpus_id, CompileCorpusRequest())
        report = self.evaluator.evaluate("Solo")
        self.assertTrue(any("Low-data" in risk or "held-out" in risk for risk in report.risks))

    def test_contradictions_are_preserved(self) -> None:
        contradiction_dir = self.root / "contradictory"
        contradiction_dir.mkdir(exist_ok=True)
        messages = [
            {"author": "Taylor", "content": "I move fast and want to ship now.", "timestamp": "2026-03-22T10:00:00Z"},
            {"author": "Taylor", "content": "I have to be careful and slow because mistakes are expensive.", "timestamp": "2026-03-22T10:01:00Z"},
            {"author": "Taylor", "content": "I am not sure, but I can do this.", "timestamp": "2026-03-22T10:02:00Z"},
        ]
        (contradiction_dir / "chat.jsonl").write_text("\n".join(json.dumps(item) for item in messages), encoding="utf-8")
        corpus = self.compiler.create_corpus(CorpusCreateRequest(name="contradict", root_path=str(contradiction_dir)))
        self.compiler.compile_corpus(corpus.corpus_id, CompileCorpusRequest())
        package = self.compiler.load_replica("Taylor")
        self.assertTrue(package.person_core.contradictions)

    def test_work_artifacts_enrich_signal_inventory(self) -> None:
        corpus, _ = self._compile()
        signal_inventory = json.loads((self.store.corpus_dir(corpus.corpus_id) / "signal_inventory.json").read_text(encoding="utf-8"))
        self.assertIn("work_artifact", signal_inventory)
        self.assertIn("interview", signal_inventory)
        self.assertIn("transcript", signal_inventory)
        self.assertIn("email", signal_inventory)
        self.assertIn("review_thread", signal_inventory)
        self.assertIn("artifact_kind:feature", signal_inventory)
        self.assertIn("artifact_kind:bugfix", signal_inventory)

    @unittest.skipIf(TestClient is None, "fastapi test client dependencies unavailable")
    def test_api_end_to_end(self) -> None:
        app = create_app(self.config)
        client = TestClient(app)
        ui = client.get("/ui")
        self.assertEqual(ui.status_code, 200)
        self.assertIn('<div id="root"></div>', ui.text)
        api_health = client.get("/api/health")
        self.assertEqual(api_health.status_code, 200)
        self.assertEqual(api_health.json()["status"], "ok")
        created = client.post(
            "/corpora",
            json={
                "name": "api-corpus",
                "root_path": str(self.corpus_dir),
                "description": "API smoke corpus",
            },
        )
        self.assertEqual(created.status_code, 200)
        corpus_id = created.json()["corpus_id"]
        compiled = client.post(f"/corpora/{corpus_id}/compile", json={})
        self.assertEqual(compiled.status_code, 200)
        persons = client.get(f"/corpora/{corpus_id}/persons")
        self.assertEqual(persons.status_code, 200)
        self.assertGreaterEqual(len(persons.json()), 1)
        response = client.post("/replicas/Alice/respond", json={"prompt": "How should we approach the deadline?"})
        self.assertEqual(response.status_code, 200)
        session_id = response.json()["session_id"]
        sessions = client.get("/replicas/Alice/sessions")
        self.assertEqual(sessions.status_code, 200)
        self.assertGreaterEqual(len(sessions.json()), 1)
        analytics_list = client.get("/replicas/Alice/analytics")
        self.assertEqual(analytics_list.status_code, 200)
        self.assertGreaterEqual(len(analytics_list.json()), 1)
        session = client.get(f"/sessions/{session_id}")
        self.assertEqual(session.status_code, 200)
        self.assertTrue(session.json()["goals"])
        session_analytics = client.get(f"/sessions/{session_id}/analytics")
        self.assertEqual(session_analytics.status_code, 200)
        self.assertIn("peak_stress", session_analytics.json())
        replay = client.post(f"/sessions/{session_id}/replay")
        self.assertEqual(replay.status_code, 200)
        replays = client.get("/replicas/Alice/replays")
        self.assertEqual(replays.status_code, 200)
        self.assertGreaterEqual(len(replays.json()), 1)
        comparisons = client.get("/replicas/Alice/branch-comparisons")
        self.assertEqual(comparisons.status_code, 200)
        evaluation = client.post("/evaluations/Alice")
        self.assertEqual(evaluation.status_code, 200)
        self.assertIn("calibration", evaluation.json())
        self.assertIn("judge_disagreement", evaluation.json())


if __name__ == "__main__":
    unittest.main()
