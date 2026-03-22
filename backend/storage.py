from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from backend.config import AppConfig, DEFAULT_CONFIG
from backend.schemas import (
    BranchComparisonReport,
    CorpusRecord,
    DossierSource,
    EvaluationReport,
    OrchestrationReport,
    ReplicaPackage,
    RuntimeSession,
    SessionAnalyticsReport,
    SessionReplayReport,
    TaskFitResponse,
)
from backend.utils import ensure_dir, read_json, slugify, write_json


class LocalJsonStore:
    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or DEFAULT_CONFIG
        self.root = ensure_dir(self.config.storage.root_dir)

    def _model_dump(self, value: BaseModel | dict[str, Any] | list[Any]) -> Any:
        if isinstance(value, BaseModel):
            return value.model_dump(mode="json")
        if isinstance(value, list):
            return [self._model_dump(item) for item in value]
        if isinstance(value, dict):
            return {key: self._model_dump(item) for key, item in value.items()}
        return value

    def corpus_dir(self, corpus_id: str) -> Path:
        return ensure_dir(self.root / "corpora" / corpus_id)

    def replica_dir(self, person_id: str) -> Path:
        return ensure_dir(self.root / "replicas" / slugify(person_id))

    def persons_root(self) -> Path:
        return ensure_dir(self.root / "persons")

    def person_profile_dir(self, person_id: str) -> Path:
        return ensure_dir(self.persons_root() / slugify(person_id))

    def evaluation_dir(self, evaluation_id: str) -> Path:
        return ensure_dir(self.root / "evaluations" / evaluation_id)

    def task_fit_root(self) -> Path:
        return ensure_dir(self.root / "task_fit")

    def orchestrations_root(self) -> Path:
        return ensure_dir(self.root / "orchestrations")

    def sessions_root(self) -> Path:
        return ensure_dir(self.root / self.config.storage.sessions_dirname)

    def session_dir(self, session_id: str) -> Path:
        return ensure_dir(self.sessions_root() / session_id)

    def workspace_root(self) -> Path:
        return ensure_dir(self.root / self.config.storage.workspaces_dirname)

    def workspace_dir(self, session_id: str, branch_id: str | None = None) -> Path:
        base = self.workspace_root() / session_id
        if branch_id:
            base = base / branch_id
        return ensure_dir(base)

    def save_corpus(self, corpus: CorpusRecord) -> None:
        write_json(self.corpus_dir(corpus.corpus_id) / "corpus.json", corpus.model_dump(mode="json"))

    def load_corpus(self, corpus_id: str) -> CorpusRecord:
        return CorpusRecord.model_validate(read_json(self.corpus_dir(corpus_id) / "corpus.json"))

    def save_artifact(self, base: Path, name: str, payload: BaseModel | dict[str, Any] | list[Any]) -> None:
        write_json(base / name, self._model_dump(payload))

    def save_replica_package(self, package: ReplicaPackage) -> None:
        replica_dir = self.replica_dir(package.person_core.person_id)
        self.save_artifact(replica_dir, "person_core.json", package.person_core)
        self.save_artifact(replica_dir, "ability_profile.json", package.ability_profile)
        self.save_artifact(replica_dir, "relationship_adapters.json", package.relationship_adapters)
        self.save_artifact(replica_dir, "state_model.json", package.state_model)
        self.save_artifact(replica_dir, "style_profile.json", package.style_profile)
        self.save_artifact(replica_dir, "memory_graph.json", package.memory_graph)
        self.save_artifact(replica_dir, "conscious_self_view.json", package.conscious_self_view)
        self.save_artifact(replica_dir, "subconscious_dossier.json", package.subconscious_dossier)
        self.save_artifact(replica_dir, "runtime_policy.json", package.runtime_policy)
        self.save_artifact(replica_dir, "synthesis_report.json", package.synthesis_report)
        self.save_artifact(replica_dir, "evidence_index.json", package.evidence_index)
        self.save_artifact(replica_dir, "held_out_examples.json", package.held_out_examples)
        self.save_artifact(replica_dir, "memory_edges.json", package.memory_edges)
        self.save_artifact(replica_dir, "replica_package.json", package)

    def load_replica_package(self, person_id: str) -> ReplicaPackage:
        return ReplicaPackage.model_validate(read_json(self.replica_dir(person_id) / "replica_package.json"))

    def save_dossier_source(self, source: DossierSource) -> None:
        self.save_artifact(self.replica_dir(source.person_id), "dossier_source.json", source)

    def load_dossier_source(self, person_id: str) -> DossierSource:
        return DossierSource.model_validate(read_json(self.replica_dir(person_id) / "dossier_source.json"))

    def bootstrap_dir(self, person_id: str) -> Path:
        return ensure_dir(self.replica_dir(person_id) / "bootstrap")

    def save_bootstrap_files(self, person_id: str, files: dict[str, str]) -> list[str]:
        base = self.bootstrap_dir(person_id)
        manifest: list[str] = []
        for name, content in files.items():
            path = base / name
            path.write_text(content, encoding="utf-8")
            manifest.append(name)
        write_json(base / "manifest.json", sorted(manifest))
        return sorted(manifest)

    def materialize_bootstrap(self, person_id: str, workspace_dir: Path) -> list[str]:
        base = self.bootstrap_dir(person_id)
        manifest_path = base / "manifest.json"
        if not manifest_path.exists():
            return []
        manifest = read_json(manifest_path)
        written: list[str] = []
        ensure_dir(workspace_dir)
        for name in manifest:
            shutil.copy2(base / name, workspace_dir / name)
            written.append(name)
        return written

    def save_person_dossier(self, person_id: str, files: dict[str, str]) -> None:
        profile_dir = self.person_profile_dir(person_id)
        manifest: list[str] = []
        for name, content in files.items():
            path = profile_dir / name
            ensure_dir(path.parent)
            path.write_text(content, encoding="utf-8")
            manifest.append(name)
        write_json(profile_dir / "manifest.json", sorted(manifest))

    def save_evaluation(self, report: EvaluationReport) -> None:
        write_json(self.evaluation_dir(report.evaluation_id) / "evaluation_report.json", report.model_dump(mode="json"))

    def save_session(self, session: RuntimeSession) -> None:
        self.save_artifact(self.session_dir(session.session_id), "session.json", session)

    def load_session(self, session_id: str) -> RuntimeSession:
        return RuntimeSession.model_validate(read_json(self.session_dir(session_id) / "session.json"))

    def save_replay_report(self, report: SessionReplayReport) -> None:
        self.save_artifact(self.session_dir(report.source_session_id), f"replay_{report.replay_id}.json", report)
        replica_dir = ensure_dir(self.replica_dir(report.person_id) / "replays")
        self.save_artifact(replica_dir, f"{report.source_session_id}_{report.replay_id}.json", report)

    def list_replay_reports(self, person_id: str) -> list[SessionReplayReport]:
        replay_dir = self.replica_dir(person_id) / "replays"
        if not replay_dir.exists():
            return []
        reports = []
        for path in sorted(replay_dir.glob("*.json")):
            reports.append(SessionReplayReport.model_validate(read_json(path)))
        return reports

    def save_session_analytics(self, report: SessionAnalyticsReport) -> None:
        self.save_artifact(self.session_dir(report.session_id), "analytics.json", report)
        replica_dir = ensure_dir(self.replica_dir(report.person_id) / "analytics")
        self.save_artifact(replica_dir, f"{report.session_id}.json", report)

    def load_session_analytics(self, session_id: str) -> SessionAnalyticsReport:
        return SessionAnalyticsReport.model_validate(read_json(self.session_dir(session_id) / "analytics.json"))

    def list_session_analytics(self, person_id: str) -> list[SessionAnalyticsReport]:
        analytics_dir = self.replica_dir(person_id) / "analytics"
        if not analytics_dir.exists():
            return []
        reports = []
        for path in sorted(analytics_dir.glob("*.json")):
            reports.append(SessionAnalyticsReport.model_validate(read_json(path)))
        return reports

    def save_branch_comparison(self, report: BranchComparisonReport) -> None:
        self.save_artifact(self.replica_dir(report.person_id) / "branch_comparisons", f"{report.comparison_id}.json", report)

    def list_branch_comparisons(self, person_id: str) -> list[BranchComparisonReport]:
        base = self.replica_dir(person_id) / "branch_comparisons"
        if not base.exists():
            return []
        reports = []
        for path in sorted(base.glob("*.json")):
            reports.append(BranchComparisonReport.model_validate(read_json(path)))
        return reports

    def list_sessions_for_person(self, person_id: str) -> list[RuntimeSession]:
        sessions = []
        for path in sorted(self.sessions_root().glob("*/session.json")):
            session = RuntimeSession.model_validate(read_json(path))
            if session.person_id == person_id:
                sessions.append(session)
        return sessions

    def memory_db_path(self) -> Path:
        return self.root / "memory.sqlite3"

    def list_person_dirs(self) -> list[str]:
        base = self.root / "replicas"
        if not base.exists():
            return []
        return sorted(entry.name for entry in base.iterdir() if entry.is_dir())

    def save_task_fit_response(self, report: TaskFitResponse) -> None:
        self.save_artifact(self.task_fit_root(), f"{report.task_fit_id}.json", report)

    def save_orchestration_report(self, report: OrchestrationReport) -> None:
        self.save_artifact(self.orchestrations_root(), f"{report.orchestration_id}.json", report)
