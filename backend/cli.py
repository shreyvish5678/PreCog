from __future__ import annotations

import argparse
import json
from pathlib import Path

from backend.compiler.dossier_service import DossierCompilerService
from backend.compiler.service import CorpusCompilerService
from backend.config import AppConfig
from backend.evaluator import EvaluatorService
from backend.runtime.orchestrator import DossierOrchestratorService
from backend.runtime.simulator import ReplicaRuntimeService
from backend.schemas import (
    BranchSimulationRequest,
    CompileCorpusRequest,
    CorpusCreateRequest,
    DossierCompileRequest,
    OrchestrationRequest,
    RocketRideConfig,
    RespondRequest,
    SimulateRequest,
    TaskFitRequest,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Replica agent research pipeline CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    register = subparsers.add_parser("register-corpus")
    register.add_argument("--name", required=True)
    register.add_argument("--root-path", required=True)
    register.add_argument("--description")
    register.add_argument("--target-person")

    compile_cmd = subparsers.add_parser("compile")
    compile_cmd.add_argument("--corpus-id", required=True)
    compile_cmd.add_argument("--target-person")
    compile_cmd.add_argument("--deep-target-person")
    _add_rocketride_args(compile_cmd)

    compile_dossiers = subparsers.add_parser("compile-dossiers")
    compile_dossiers.add_argument("--root-path", required=True)
    compile_dossiers.add_argument("--target-person")

    subparsers.add_parser("ensure-agent-stack")

    respond = subparsers.add_parser("respond")
    respond.add_argument("--person-id", required=True)
    respond.add_argument("--prompt", required=True)
    respond.add_argument("--relationship", default="peer")
    respond.add_argument("--session-id")

    simulate = subparsers.add_parser("simulate")
    simulate.add_argument("--person-id", required=True)
    simulate.add_argument("--task", required=True)
    simulate.add_argument("--relationship", default="peer")
    simulate.add_argument("--max-steps", type=int, default=6)
    simulate.add_argument("--session-id")

    branches = subparsers.add_parser("branches")
    branches.add_argument("--person-id", required=True)
    branches.add_argument("--task", required=True)
    branches.add_argument("--relationship", default="peer")
    branches.add_argument("--max-steps", type=int, default=6)
    branches.add_argument("--overlays-json")
    branches.add_argument("--session-id")

    branch_comparisons = subparsers.add_parser("branch-comparisons")
    branch_comparisons.add_argument("--person-id", required=True)

    sessions = subparsers.add_parser("sessions")
    sessions.add_argument("--person-id", required=True)

    analytics = subparsers.add_parser("analytics")
    analytics.add_argument("--person-id", required=True)

    rank_task = subparsers.add_parser("rank-task")
    rank_task.add_argument("--task", required=True)
    rank_task.add_argument("--root-path", default="persons")
    rank_task.add_argument("--relationship", default="peer")

    orchestrate = subparsers.add_parser("orchestrate")
    orchestrate.add_argument("--task", required=True)
    orchestrate.add_argument("--root-path", default="persons")
    orchestrate.add_argument("--relationship", default="peer")
    orchestrate.add_argument("--max-branches", type=int, default=5)
    orchestrate.add_argument("--max-steps", type=int, default=6)

    session = subparsers.add_parser("session")
    session.add_argument("--session-id", required=True)

    session_analytics = subparsers.add_parser("session-analytics")
    session_analytics.add_argument("--session-id", required=True)

    replay = subparsers.add_parser("replay-session")
    replay.add_argument("--session-id", required=True)

    replays = subparsers.add_parser("replays")
    replays.add_argument("--person-id", required=True)

    evaluate = subparsers.add_parser("evaluate")
    evaluate.add_argument("--person-id", required=True)

    pipeline = subparsers.add_parser("pipeline")
    pipeline.add_argument("--name", required=True)
    pipeline.add_argument("--root-path", required=True)
    pipeline.add_argument("--task", required=True)
    pipeline.add_argument("--prompt", required=True)
    pipeline.add_argument("--relationship", default="peer")
    pipeline.add_argument("--target-person")
    pipeline.add_argument("--max-steps", type=int, default=6)
    _add_rocketride_args(pipeline)

    parser.add_argument("--storage-root", default=".replica_data")
    return parser


def _add_rocketride_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--use-rocketride", action="store_true")
    parser.add_argument("--rocket-pipeline-path")
    parser.add_argument("--rocket-token")
    parser.add_argument("--rocket-uri")
    parser.add_argument("--rocket-apikey")
    parser.add_argument("--rocket-threads", type=int)
    parser.add_argument("--rocket-ttl-seconds", type=int)
    parser.add_argument("--rocket-arg", action="append", default=[])
    parser.add_argument("--rocket-no-use-existing", action="store_true")


def _rocketride_config_from_args(args: argparse.Namespace) -> RocketRideConfig | None:
    if not getattr(args, "use_rocketride", False):
        return None
    return RocketRideConfig(
        enabled=True,
        uri=args.rocket_uri,
        apikey=args.rocket_apikey,
        pipeline_path=args.rocket_pipeline_path,
        task_token=args.rocket_token,
        threads=args.rocket_threads,
        ttl_seconds=args.rocket_ttl_seconds,
        args=list(args.rocket_arg or []),
        use_existing=not bool(args.rocket_no_use_existing),
    )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    config = AppConfig.model_validate({"storage": {"root_dir": args.storage_root}})
    compiler = CorpusCompilerService(config=config)
    dossier_compiler = DossierCompilerService(store=compiler.store, config=config)
    runtime = ReplicaRuntimeService(store=compiler.store, config=config)
    orchestrator = DossierOrchestratorService(store=compiler.store, config=config)
    evaluator = EvaluatorService(compiler.store)

    if args.command == "register-corpus":
        corpus = compiler.create_corpus(
            CorpusCreateRequest(
                name=args.name,
                root_path=args.root_path,
                description=args.description,
                target_person=args.target_person,
            )
        )
        print(json.dumps(corpus.model_dump(mode="json"), indent=2))
        return

    if args.command == "compile":
        result = compiler.compile_corpus(
            args.corpus_id,
            CompileCorpusRequest(
                target_person=args.target_person,
                deep_target_person=args.deep_target_person,
                rocketride=_rocketride_config_from_args(args),
            ),
        )
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "compile-dossiers":
        result = dossier_compiler.compile_dossiers(
            DossierCompileRequest(root_path=args.root_path, target_person=args.target_person)
        )
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "ensure-agent-stack":
        result = orchestrator.ensure_agentic_stack()
        print(json.dumps([item.model_dump(mode="json") for item in result], indent=2))
        return

    if args.command == "respond":
        result = runtime.respond(args.person_id, RespondRequest(prompt=args.prompt, relationship=args.relationship, session_id=args.session_id))
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "simulate":
        result = runtime.simulate(
            args.person_id,
            SimulateRequest(task=args.task, relationship=args.relationship, max_steps=args.max_steps, session_id=args.session_id),
        )
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "branches":
        overlays = json.loads(args.overlays_json) if args.overlays_json else {}
        result = runtime.branch_simulate(
            args.person_id,
            BranchSimulationRequest(task=args.task, relationship=args.relationship, max_steps=args.max_steps, overlays=overlays, session_id=args.session_id),
        )
        print(json.dumps([item.model_dump(mode="json") for item in result], indent=2))
        return

    if args.command == "branch-comparisons":
        result = runtime.list_branch_comparisons(args.person_id)
        print(json.dumps([item.model_dump(mode="json") for item in result], indent=2))
        return

    if args.command == "sessions":
        result = runtime.list_sessions(args.person_id)
        print(json.dumps([item.model_dump(mode="json") for item in result], indent=2))
        return

    if args.command == "analytics":
        result = runtime.list_session_analytics(args.person_id)
        print(json.dumps([item.model_dump(mode="json") for item in result], indent=2))
        return

    if args.command == "rank-task":
        result = orchestrator.rank_task(
            TaskFitRequest(task=args.task, root_path=args.root_path, relationship=args.relationship),
            root_path=args.root_path,
        )
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "orchestrate":
        result = orchestrator.orchestrate(
            OrchestrationRequest(
                task=args.task,
                root_path=args.root_path,
                relationship=args.relationship,
                max_branches=args.max_branches,
                max_steps=args.max_steps,
            )
        )
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "session":
        result = runtime.get_session(args.session_id)
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "session-analytics":
        result = runtime.get_session_analytics(args.session_id)
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "replay-session":
        result = runtime.replay_session(args.session_id)
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "replays":
        result = compiler.store.list_replay_reports(args.person_id)
        print(json.dumps([item.model_dump(mode="json") for item in result], indent=2))
        return

    if args.command == "evaluate":
        result = evaluator.evaluate(args.person_id)
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return

    if args.command == "pipeline":
        corpus = compiler.create_corpus(
            CorpusCreateRequest(
                name=args.name,
                root_path=args.root_path,
                target_person=args.target_person,
                description="End-to-end pipeline run",
            )
        )
        compiled = compiler.compile_corpus(
            corpus.corpus_id,
            CompileCorpusRequest(target_person=args.target_person, rocketride=_rocketride_config_from_args(args)),
        )
        if args.target_person:
            person_id = args.target_person
        elif compiled.compiled_person_ids:
            person_id = compiled.compiled_person_ids[0]
        else:
            raise SystemExit("No compiled person available.")
        respond_result = runtime.respond(person_id, RespondRequest(prompt=args.prompt, relationship=args.relationship))
        simulate_result = runtime.simulate(
            person_id,
            SimulateRequest(task=args.task, relationship=args.relationship, max_steps=args.max_steps),
        )
        branch_result = runtime.branch_simulate(
            person_id,
            BranchSimulationRequest(task=args.task, relationship=args.relationship, max_steps=args.max_steps),
        )
        evaluation = evaluator.evaluate(person_id)
        summary = {
            "corpus_id": corpus.corpus_id,
            "compiled_person_id": person_id,
            "respond": respond_result.model_dump(mode="json"),
            "simulate": simulate_result.model_dump(mode="json"),
            "branches": [item.model_dump(mode="json") for item in branch_result],
            "evaluation": evaluation.model_dump(mode="json"),
        }
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
