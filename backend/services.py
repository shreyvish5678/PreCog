from __future__ import annotations

from dataclasses import dataclass

from backend.compiler.dossier_service import DossierCompilerService
from backend.compiler.service import CorpusCompilerService
from backend.config import AppConfig, DEFAULT_CONFIG
from backend.evaluator import EvaluatorService
from backend.runtime.orchestrator import DossierOrchestratorService
from backend.runtime.simulator import ReplicaRuntimeService
from backend.storage import LocalJsonStore


@dataclass
class AppServices:
    config: AppConfig
    store: LocalJsonStore
    compiler: CorpusCompilerService
    dossier_compiler: DossierCompilerService
    runtime: ReplicaRuntimeService
    orchestrator: DossierOrchestratorService
    evaluator: EvaluatorService


def build_services(config: AppConfig | None = None) -> AppServices:
    resolved_config = config or DEFAULT_CONFIG
    store = LocalJsonStore(resolved_config)
    compiler = CorpusCompilerService(store=store, config=resolved_config)
    dossier_compiler = DossierCompilerService(store=store, config=resolved_config)
    runtime = ReplicaRuntimeService(store=store, config=resolved_config)
    orchestrator = DossierOrchestratorService(store=store, config=resolved_config)
    evaluator = EvaluatorService(store)
    return AppServices(
        config=resolved_config,
        store=store,
        compiler=compiler,
        dossier_compiler=dossier_compiler,
        runtime=runtime,
        orchestrator=orchestrator,
        evaluator=evaluator,
    )
