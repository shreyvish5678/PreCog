from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re

from backend.config import AppConfig, DEFAULT_CONFIG
from backend.runtime.memory_store import MemoryStore
from backend.schemas import (
    AbilityProfile,
    ConsciousSelfView,
    DossierCompileRequest,
    DossierCompileResponse,
    DossierSource,
    EvidenceIndexEntry,
    EvidenceSpan,
    MemoryEdge,
    MemoryItem,
    PersonCore,
    RelationshipAdapters,
    ReplicaPackage,
    RuntimePolicy,
    SourcePointer,
    StateModel,
    StyleProfile,
    SubconsciousDossier,
    SynthesisReport,
    TraitScore,
)
from backend.storage import LocalJsonStore
from backend.utils import clamp, slugify


REQUIRED_DOSSIER_FILES = {
    "identity": "IDENTITY.md",
    "values": "VALUES.md",
    "goals": "GOALS.md",
    "fears": "FEARS.md",
    "motivations": "MOTIVATIONS.md",
    "constraints": "CONSTRAINTS.md",
    "decision_style": "DECISION_STYLE.md",
    "relationships": "RELATIONSHIPS.md",
    "communication_style": "COMMUNICATION_STYLE.md",
    "current_state": "CURRENT_STATE.md",
    "memory": "MEMORY.md",
}

SECTION_WEIGHTS = {
    "identity": 1.2,
    "values": 1.15,
    "goals": 1.1,
    "motivations": 1.1,
    "decision_style": 1.05,
    "current_state": 1.0,
    "communication_style": 1.0,
    "relationships": 1.0,
    "constraints": 0.95,
    "fears": 1.0,
    "memory": 0.9,
}


class DossierCompilerService:
    def __init__(self, store: LocalJsonStore | None = None, config: AppConfig | None = None) -> None:
        self.config = config or DEFAULT_CONFIG
        self.store = store or LocalJsonStore(self.config)
        self.memory_store = MemoryStore(self.store.memory_db_path())

    def compile_dossiers(self, request: DossierCompileRequest) -> DossierCompileResponse:
        root = Path(request.root_path)
        if not root.exists():
            raise FileNotFoundError(f"Dossier root does not exist: {root}")
        compiled_person_ids: list[str] = []
        bootstrap_files: dict[str, list[str]] = {}
        for person_dir in sorted(path for path in root.iterdir() if path.is_dir()):
            if request.target_person and slugify(person_dir.name) != slugify(request.target_person):
                continue
            source = self._load_source(person_dir)
            package = self._compile_source(source)
            self.store.save_dossier_source(source)
            self.store.save_replica_package(package)
            self.memory_store.replace_person_memory(source.person_id, package.memory_graph, package.memory_edges)
            bootstrap_manifest = self.store.save_bootstrap_files(source.person_id, self._build_bootstrap_files(source, package))
            compiled_person_ids.append(source.person_id)
            bootstrap_files[source.person_id] = bootstrap_manifest
        return DossierCompileResponse(
            root_path=str(root),
            compiled_person_ids=compiled_person_ids,
            bootstrap_files=bootstrap_files,
        )

    def _load_source(self, person_dir: Path) -> DossierSource:
        contents: dict[str, str] = {}
        source_files: list[str] = []
        for field, filename in REQUIRED_DOSSIER_FILES.items():
            path = person_dir / filename
            if not path.exists():
                raise FileNotFoundError(f"Missing dossier file for {person_dir.name}: {filename}")
            contents[field] = path.read_text(encoding="utf-8")
            source_files.append(str(path))
        display_name = person_dir.name
        return DossierSource(
            person_id=slugify(display_name),
            display_name=display_name,
            root_path=str(person_dir),
            source_files=source_files,
            **contents,
        )

    def _compile_source(self, source: DossierSource) -> ReplicaPackage:
        sections = self._sections(source)
        person_core = self._build_person_core(source, sections)
        ability_profile = self._build_ability_profile(source, sections)
        relationship_adapters = self._build_relationship_adapters(source, sections)
        state_model = self._build_state_model(source, sections)
        style_profile = self._build_style_profile(source, sections)
        memory_graph = self._build_memory_graph(source)
        memory_edges = self._build_memory_edges(source.person_id, memory_graph)
        conscious_self_view = self._build_conscious_self_view(source, person_core, ability_profile, state_model)
        subconscious_dossier = self._build_subconscious_dossier(source, person_core, state_model, sections)
        runtime_policy = self._build_runtime_policy(source, person_core, style_profile)
        synthesis_report = self._build_synthesis_report(source, person_core, state_model, ability_profile, sections)
        evidence_index = self._build_evidence_index(source, sections)
        return ReplicaPackage(
            person_core=person_core,
            ability_profile=ability_profile,
            relationship_adapters=relationship_adapters,
            state_model=state_model,
            style_profile=style_profile,
            memory_graph=memory_graph,
            conscious_self_view=conscious_self_view,
            subconscious_dossier=subconscious_dossier,
            runtime_policy=runtime_policy,
            synthesis_report=synthesis_report,
            evidence_index=evidence_index,
            memory_edges=memory_edges,
        )

    def _sections(self, source: DossierSource) -> dict[str, str]:
        return {
            "identity": source.identity,
            "values": source.values,
            "goals": source.goals,
            "fears": source.fears,
            "motivations": source.motivations,
            "constraints": source.constraints,
            "decision_style": source.decision_style,
            "relationships": source.relationships,
            "communication_style": source.communication_style,
            "current_state": source.current_state,
            "memory": source.memory,
        }

    def _build_person_core(self, source: DossierSource, sections: dict[str, str]) -> PersonCore:
        traits = {
            "warmth": self._score_dimension(source, sections, ("communication_style", "relationships"), ("warm", "supportive", "caring", "safer", "affectionate")),
            "directness": self._score_dimension(source, sections, ("communication_style", "decision_style"), ("direct", "blunt", "imperative", "command", "clear")),
            "assertiveness": self._score_dimension(source, sections, ("identity", "decision_style", "motivations"), ("assertive", "impose", "push", "drive", "high-conviction")),
            "curiosity": self._score_dimension(source, sections, ("identity", "goals", "decision_style"), ("research", "curious", "explore", "framework", "question")),
            "patience": self._score_dimension(source, sections, ("communication_style", "current_state"), ("patient", "measured", "coherent", "stabilize")),
            "conflict_avoidance": self._score_dimension(source, sections, ("relationships", "fears"), ("avoid conflict", "de-escalate", "repair", "warm trust")),
            "emotional_openness": self._score_dimension(source, sections, ("identity", "current_state", "communication_style"), ("emotion", "vulnerable", "reflective", "articulate", "bruise")),
            "perfectionism": self._score_dimension(source, sections, ("values", "goals", "decision_style"), ("quality", "craft", "polish", "worthy", "defensible")),
            "risk_tolerance": self._score_dimension(source, sections, ("motivations", "identity", "goals"), ("ambition", "risk", "yc", "elite", "startup", "breakthrough")),
            "visible_progress_bias": self._score_dimension(source, sections, ("values", "motivations", "decision_style"), ("ship", "visible progress", "momentum", "lock in", "fast")),
            "scope_cutting_bias": self._score_dimension(source, sections, ("decision_style", "current_state"), ("narrow", "scope", "aggressively", "cut", "mvp")),
        }
        values = {
            "speed": self._score_dimension(source, sections, ("values", "motivations", "goals"), ("speed", "fast", "urgent", "momentum", "same day")),
            "craft": self._score_dimension(source, sections, ("values", "goals", "communication_style"), ("craft", "quality", "coherent", "polish", "defensible")),
            "truth": self._score_dimension(source, sections, ("values", "identity"), ("truth", "real", "substance", "honest", "not fake")),
            "autonomy": self._score_dimension(source, sections, ("values", "identity", "motivations"), ("autonomy", "independence", "own path", "not ordinary")),
            "harmony": self._score_dimension(source, sections, ("relationships", "communication_style"), ("support", "safer", "repair", "warm", "cohesion")),
            "recognition": self._score_dimension(source, sections, ("motivations", "identity", "goals"), ("prestige", "elite", "yc", "recognition", "status")),
        }
        fears = {
            "fear_of_failure": self._score_dimension(source, sections, ("fears", "current_state", "motivations"), ("failure", "waste", "not enough", "missed window", "fall short")),
            "fear_of_rejection": self._score_dimension(source, sections, ("fears", "memory"), ("rejection", "waitlist", "accepted", "symbolic rejection")),
            "fear_of_embarrassment": self._score_dimension(source, sections, ("fears", "identity"), ("embarrass", "public disrespect", "status", "exposed")),
            "fear_of_losing_control": self._score_dimension(source, sections, ("fears", "constraints", "memory"), ("control", "dependence", "parents", "external control")),
            "fear_of_disappointing_others": self._score_dimension(source, sections, ("fears", "relationships"), ("disappoint", "let down", "expectation")),
            "fear_of_conflict": self._score_dimension(source, sections, ("fears", "relationships"), ("conflict", "friction", "power struggle")),
            "fear_of_stagnation": self._score_dimension(source, sections, ("fears", "motivations", "identity"), ("stagnation", "ordinary", "mediocrity", "waste")),
        }
        work_style = {
            "visible_progress_bias": traits["visible_progress_bias"],
            "scope_cutting_bias": traits["scope_cutting_bias"],
            "help_seeking_delay": self._score_dimension(source, sections, ("constraints", "decision_style"), ("help-seeking", "asks for help late", "hesitate", "delay")),
            "overengineering_tendency": self._score_dimension(source, sections, ("identity", "decision_style", "values"), ("architecture", "system-level", "deep thinking", "overcomplicating")),
            "quality_focus": self._score_dimension(source, sections, ("values", "goals"), ("quality", "polish", "worthy", "defensible")),
            "debugging": self._score_dimension(source, sections, ("memory", "goals", "identity"), ("debug", "bug", "fix", "tool failure")),
            "architecture": self._score_dimension(source, sections, ("identity", "memory", "decision_style"), ("architecture", "workflow", "system", "coherence")),
            "review_rigor": self._score_dimension(source, sections, ("values", "goals"), ("scrutiny", "review", "defensible", "serious outsiders")),
            "collaboration_drive": self._score_dimension(source, sections, ("relationships", "goals"), ("team", "co-builder", "mutual", "support", "collaborative")),
            "outreach_drive": self._score_dimension(source, sections, ("goals", "identity", "relationships"), ("outreach", "contacts", "stakeholder", "users", "narrative")),
        }
        identity_narrative = [
            f"I am {source.display_name}, and I act through the patterns preserved in my dossier.",
            f"I optimize most for {self._top_names(values, 3)}.",
            f"Under pressure I usually move through {self._top_names(work_style, 3)}.",
            f"My self-story is anchored by {self._top_text_lines(source.identity, 1)[0] if self._top_text_lines(source.identity, 1) else 'ambition, memory, and pressure.'}",
        ]
        contradictions = self._contradiction_lines(sections)
        return PersonCore(
            person_id=source.person_id,
            display_name=source.display_name,
            identity_narrative=identity_narrative,
            traits=traits,
            values=values,
            fears=fears,
            work_style=work_style,
            contradictions=contradictions,
        )

    def _build_ability_profile(self, source: DossierSource, sections: dict[str, str]) -> AbilityProfile:
        abilities = {
            "verbal_reasoning": self._score_dimension(source, sections, ("communication_style", "identity"), ("clear", "explain", "articulate", "narrative", "framing"), base=0.35),
            "systems_thinking": self._score_dimension(source, sections, ("identity", "decision_style", "memory"), ("system", "architecture", "workflow", "coherence", "multi-step"), base=0.35),
            "working_memory_baseline": self._score_dimension(source, sections, ("current_state", "identity"), ("full speed", "deep work", "coherent", "carry", "overload"), base=0.3),
            "learning_speed": self._score_dimension(source, sections, ("goals", "current_state"), ("rebuild", "improve", "growth", "learn", "prepared"), base=0.3),
            "emotional_intelligence": self._score_dimension(source, sections, ("relationships", "communication_style", "current_state"), ("support", "emotional", "safer", "repair", "care"), base=0.35),
            "communication": self._score_dimension(source, sections, ("communication_style", "relationships"), ("communicate", "clear", "outreach", "narrative", "guide"), base=0.35),
        }
        skills = {
            "frontend": self._score_dimension(source, sections, ("goals", "memory"), ("frontend", "ui", "ux", "landing page", "demo"), base=0.25),
            "backend": self._score_dimension(source, sections, ("identity", "memory", "goals"), ("backend", "api", "system", "workflow", "technical"), base=0.25),
            "product_sense": self._score_dimension(source, sections, ("identity", "goals", "values"), ("product", "users", "market", "narrative", "wedge"), base=0.3),
            "debugging": self._score_dimension(source, sections, ("memory", "goals", "constraints"), ("debug", "fix", "tool failure", "rework", "bugs"), base=0.25),
            "writing": self._score_dimension(source, sections, ("communication_style", "goals"), ("docs", "writing", "framing", "explain", "prompt files"), base=0.25),
            "outreach": self._score_dimension(source, sections, ("goals", "relationships", "identity"), ("outreach", "contacts", "stakeholders", "users", "marketing"), base=0.25),
        }
        return AbilityProfile(person_id=source.person_id, abilities=abilities, skills=skills)

    def _build_relationship_adapters(self, source: DossierSource, sections: dict[str, str]) -> RelationshipAdapters:
        peer = {
            "directness_delta": self._score_dimension(source, sections, ("relationships",), ("peer", "co-builder", "chaotic", "intense"), base=0.1),
            "warmth_delta": self._score_dimension(source, sections, ("relationships",), ("warm", "loyal", "mutual support"), base=0.1),
        }
        mentor = {
            "directness_delta": self._score_dimension(source, sections, ("relationships",), ("mentor", "guide", "assign", "direct"), base=0.1),
            "approval_sensitivity_delta": self._score_dimension(source, sections, ("fears", "relationships"), ("expectation", "prove", "recognized"), base=0.08),
        }
        critic = {
            "defensiveness_trigger_delta": self._score_dimension(source, sections, ("relationships", "fears"), ("criticism", "public disrespect", "ego", "power struggle"), base=0.08),
            "hedging_delta": self._score_dimension(source, sections, ("communication_style",), ("measured", "careful", "explain"), base=0.08),
        }
        close_friend = {
            "warmth_delta": self._score_dimension(source, sections, ("relationships", "communication_style"), ("affectionate", "brotherly", "supportive", "safer"), base=0.12),
            "self_disclosure_delta": self._score_dimension(source, sections, ("current_state", "identity"), ("vulnerable", "bruise", "frustration", "pressure"), base=0.08),
        }
        return RelationshipAdapters(
            person_id=source.person_id,
            adapters={
                "peer": peer,
                "mentor": mentor,
                "critic": critic,
                "close_friend": close_friend,
            },
        )

    def _build_state_model(self, source: DossierSource, sections: dict[str, str]) -> StateModel:
        baselines = {
            "energy": self._state_score(source, ("current_state", "constraints"), ("energy", "momentum", "deep work"), ("fried", "tired", "burnout", "low-energy"), 0.58),
            "stress": self._state_score(source, ("current_state", "constraints", "fears"), ("pressure", "stakes", "deadline", "urgent"), ("steady", "supported"), 0.36),
            "focus": self._state_score(source, ("communication_style", "current_state"), ("coherent", "structured", "measured", "clear"), ("scattered", "chaos"), 0.58),
            "confidence": self._state_score(source, ("identity", "current_state"), ("capable", "serious", "strong", "competent"), ("uncertain", "underprepared", "bruised"), 0.54),
            "motivation": self._state_score(source, ("motivations", "goals", "current_state"), ("ambition", "lock in", "meaningful", "future"), ("collapse", "demoralized", "withdraw"), 0.62),
            "empathy_available": self._state_score(source, ("relationships", "communication_style"), ("supportive", "care", "repair", "safer"), ("bracing", "status protection"), 0.56),
            "burnout": self._state_score(source, ("constraints", "fears", "current_state"), ("burnout", "fried", "motivation fragility", "collapse"), ("steady", "recovered"), 0.24),
        }
        dynamics = {
            "stress_reactivity": self._state_score(source, ("fears", "current_state"), ("symbolic rejection", "status", "deadline", "pressure"), ("stable",), 0.58),
            "stress_recovery": self._state_score(source, ("communication_style", "relationships"), ("support", "repair", "framework", "clarity"), ("stuck",), 0.34),
            "energy_depletion": self._state_score(source, ("constraints", "current_state"), ("burnout", "school", "fried", "overload"), ("steady",), 0.4),
            "energy_recovery": self._state_score(source, ("current_state", "relationships"), ("support", "meaningful", "clarity", "aligned"), ("collapse",), 0.25),
            "confidence_gain": self._state_score(source, ("motivations", "goals"), ("wins", "traction", "proof", "competence"), ("rejection",), 0.36),
            "confidence_drop": self._state_score(source, ("fears", "current_state"), ("symbolic rejection", "waitlist", "underprepared", "failure"), ("steady",), 0.48),
            "burnout_accumulation": self._state_score(source, ("constraints", "fears"), ("burnout", "grind", "fragile", "collapse"), ("sustainable",), 0.4),
            "burnout_recovery": self._state_score(source, ("current_state", "relationships"), ("rebuild", "care", "supported", "clarity"), ("stuck",), 0.18),
            "help_seeking_threshold": self._state_score(source, ("decision_style", "constraints"), ("delay", "underprepared", "reflective", "hesitate"), ("collaborative",), 0.64),
            "defensiveness_threshold": self._state_score(source, ("fears", "relationships"), ("criticism", "status", "public disrespect"), ("warm", "repair"), 0.58),
        }
        return StateModel(person_id=source.person_id, baselines=baselines, dynamics=dynamics)

    def _build_style_profile(self, source: DossierSource, sections: dict[str, str]) -> StyleProfile:
        style = {
            "message_length": self._score_dimension(source, sections, ("communication_style",), ("complete thought", "explain", "framing", "structure"), base=0.45),
            "certainty_rate": self._score_dimension(source, sections, ("communication_style", "decision_style"), ("clear", "conviction", "direct"), base=0.45),
            "hedging_rate": self._score_dimension(source, sections, ("communication_style", "current_state"), ("reflective", "measured", "careful", "uncertain"), base=0.35),
            "emotional_expressiveness": self._score_dimension(source, sections, ("current_state", "communication_style"), ("emotional", "bruise", "frustration", "enthusiasm"), base=0.45),
            "humor_density": self._score_dimension(source, sections, ("communication_style", "relationships"), ("humor", "banter", "jokes"), base=0.3),
            "supportiveness": self._score_dimension(source, sections, ("communication_style", "relationships"), ("supportive", "reassure", "stabilize", "care"), base=0.45),
        }
        favorite_patterns = self._top_text_lines(source.communication_style, 6)
        return StyleProfile(person_id=source.person_id, style=style, favorite_patterns=favorite_patterns)

    def _build_memory_graph(self, source: DossierSource) -> list[MemoryItem]:
        items: list[MemoryItem] = []
        current_heading = "summary"
        for line_no, raw_line in enumerate(source.memory.splitlines(), start=1):
            stripped = raw_line.strip()
            if stripped.startswith("###"):
                current_heading = stripped.lstrip("# ").lower()
                continue
            cleaned = self._clean_line(stripped)
            if not cleaned:
                continue
            kind = self._memory_kind_for_heading(current_heading, cleaned)
            items.append(
                MemoryItem(
                    person_id=source.person_id,
                    kind=kind,
                    summary=cleaned,
                    valence=-0.1 if any(word in cleaned.lower() for word in ("burnout", "fried", "waitlist", "failure", "helpless")) else 0.15,
                    salience=0.55 if len(cleaned.split()) < 18 else 0.72,
                    tags=self._tags_for_line(cleaned)[:5],
                    participants=[source.person_id],
                    relationship="group" if kind == "social" else None,
                    evidence=[
                        EvidenceSpan(
                            excerpt=cleaned,
                            source=SourcePointer(source_file=str(Path(source.root_path) / REQUIRED_DOSSIER_FILES["memory"]), line_start=line_no, line_end=line_no),
                        )
                    ],
                )
            )
        return items[:32]

    def _build_memory_edges(self, person_id: str, memories: list[MemoryItem]) -> list[MemoryEdge]:
        edges: list[MemoryEdge] = []
        for idx, memory in enumerate(memories[:-1]):
            target = memories[idx + 1]
            relation = "same_theme" if set(memory.tags) & set(target.tags) else "supports"
            edges.append(
                MemoryEdge(
                    person_id=person_id,
                    source_memory_id=memory.memory_id,
                    target_memory_id=target.memory_id,
                    relation=relation,
                    weight=0.52 if relation == "same_theme" else 0.45,
                )
            )
        return edges[:48]

    def _build_conscious_self_view(
        self,
        source: DossierSource,
        person_core: PersonCore,
        ability_profile: AbilityProfile,
        state_model: StateModel,
    ) -> ConsciousSelfView:
        strengths = [self._pretty_name(name) for name in self._top_names_list(ability_profile.skills, 4)]
        limitations = [
            "burnout fragility" if state_model.baselines.get("burnout", TraitScore(value=0.0, confidence=0.0)).value > 0.25 else "stress spikes",
            "pressure-sensitive confidence",
            self._pretty_name(next(iter(person_core.fears.keys()))) if person_core.fears else "overreach risk",
        ]
        felt_state_language = [
            "I can feel the pressure and my appetite for momentum at the same time.",
            "If the path looks real, I get sharper and more decisive.",
            "If the work feels fake or blocked, I narrow scope or start protecting morale.",
        ]
        self_view_lines = [
            f"I am {source.display_name}.",
            f"I care most about {self._top_names(person_core.values, 3)}.",
            f"My strongest working strengths are {', '.join(strengths) if strengths else 'architecture, communication, and momentum'}.",
            f"My common pressure risks are {', '.join(limitations[:2])}.",
        ]
        return ConsciousSelfView(
            person_id=source.person_id,
            self_view_lines=self_view_lines,
            perceived_strengths=strengths,
            perceived_limitations=limitations,
            felt_state_language=felt_state_language,
        )

    def _build_subconscious_dossier(
        self,
        source: DossierSource,
        person_core: PersonCore,
        state_model: StateModel,
        sections: dict[str, str],
    ) -> SubconsciousDossier:
        hidden_drivers = {
            "speed": person_core.values.get("speed", TraitScore(value=0.5, confidence=0.4)),
            "craft": person_core.values.get("craft", TraitScore(value=0.5, confidence=0.4)),
            "recognition": person_core.values.get("recognition", TraitScore(value=0.5, confidence=0.4)),
            "fear_of_failure": person_core.fears.get("fear_of_failure", TraitScore(value=0.4, confidence=0.4)),
            "autonomy": person_core.values.get("autonomy", TraitScore(value=0.5, confidence=0.4)),
            "meaning": self._score_dimension(source, sections, ("motivations", "goals", "identity"), ("meaning", "worthy", "substance", "aligned"), base=0.4),
        }
        triggers = {
            "ambiguity_pressure": self._score_dimension(source, sections, ("decision_style", "fears"), ("unclear", "ambiguity", "figure out", "unknown"), base=0.35),
            "blocked_progress": self._score_dimension(source, sections, ("constraints", "memory"), ("blocked", "tool failure", "rework", "stalled"), base=0.4),
            "status_threat": self._score_dimension(source, sections, ("identity", "fears"), ("status", "elite", "recognized", "public disrespect"), base=0.35),
            "burnout_trigger": self._score_dimension(source, sections, ("constraints", "current_state"), ("burnout", "fried", "collapse", "motivation fragility"), base=0.35),
            "meaning_drop": self._score_dimension(source, sections, ("motivations", "goals"), ("meaningless", "fake", "empty hype", "shallow"), base=0.35),
        }
        relationship_tensions = self._relationship_tensions(source.relationships)
        return SubconsciousDossier(
            person_id=source.person_id,
            hidden_drivers=hidden_drivers,
            latent_patterns=self._latent_patterns(sections),
            contradictions=person_core.contradictions,
            triggers=triggers,
            relationship_tensions=relationship_tensions,
            state_schema={
                "burnout_baseline": state_model.baselines.get("burnout", TraitScore(value=0.2, confidence=0.4)).value,
                "confidence_baseline": state_model.baselines.get("confidence", TraitScore(value=0.55, confidence=0.4)).value,
                "sandbox_mode": "isolated_workspace",
            },
        )

    def _build_runtime_policy(self, source: DossierSource, person_core: PersonCore, style_profile: StyleProfile) -> RuntimePolicy:
        return RuntimePolicy(
            person_id=source.person_id,
            allowed_actions=[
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
            default_strategy_overlays={
                "safe_mvp": {"scope_cut_bias": 0.32, "risk_suppression": 0.24, "reflection_bonus": 0.14},
                "speed_first": {"scope_cut_bias": 0.42, "risk_acceptance": 0.28, "visible_progress_reward": 0.32},
                "architecture_first": {"planning_horizon": 0.42, "technical_debt_aversion": 0.38, "quality_bias": 0.22},
                "sales_first": {"communication_bonus": 0.28, "external_validation_bias": 0.32, "scope_cut_bias": 0.2},
                "balanced_push": {"reflection_bonus": 0.15, "visible_progress_reward": 0.2, "quality_bias": 0.18},
            },
            loop_rules=[
                "Stay in first person and act from the workspace bootstrap files.",
                "Treat branch workspaces as isolated sandboxes with local memory.",
                "The conscious layer never sees hidden dossier weights or selector internals.",
                "No skills are injected into the simulated person.",
            ],
            execution_posture={
                "preferred_backend": "claude_if_available",
                "style_markers": style_profile.favorite_patterns[:3],
                "task_focus": self._top_names(person_core.work_style, 3),
            },
            sandbox_posture={
                "mode": "isolated_workspace",
                "external_side_effects": False,
                "bootstrap_files": ["AGENTS.md", "SOUL.md", "IDENTITY.md", "MEMORY.md", "CURRENT_STATE.md"],
            },
        )

    def _build_synthesis_report(
        self,
        source: DossierSource,
        person_core: PersonCore,
        state_model: StateModel,
        ability_profile: AbilityProfile,
        sections: dict[str, str],
    ) -> SynthesisReport:
        summary = [
            f"{source.display_name} is driven by {self._top_names(person_core.values, 3)}.",
            f"Likely strongest at {self._top_names(ability_profile.skills, 3)}.",
            f"Common pressure risks revolve around {self._top_names(person_core.fears, 2)}.",
        ]
        dynamic_patterns = [
            "Momentum rises when the work feels meaningful and real.",
            "Confidence drops faster when public proof or symbolic validation goes negative.",
            "Blocked tools and stalled progress amplify urgency and burnout together.",
        ]
        if state_model.baselines.get("burnout", TraitScore(value=0.0, confidence=0.0)).value > 0.3:
            dynamic_patterns.append("Burnout risk should be treated as an active runtime variable, not a background note.")
        return SynthesisReport(
            person_id=source.person_id,
            summary=summary,
            contradiction_map=person_core.contradictions,
            stable_patterns=self._latent_patterns(sections)[:6],
            dynamic_patterns=dynamic_patterns,
            research_notes=[
                "Compiled from dossier markdown rather than raw chat logs.",
                "Scores use deterministic lexical and section-weight heuristics.",
            ],
        )

    def _build_evidence_index(self, source: DossierSource, sections: dict[str, str]) -> list[EvidenceIndexEntry]:
        entries: list[EvidenceIndexEntry] = []
        for name, text in sections.items():
            lines = self._top_text_lines(text, 2)
            if not lines:
                continue
            source_path = str(Path(source.root_path) / REQUIRED_DOSSIER_FILES[name])
            entries.append(
                EvidenceIndexEntry(
                    person_id=source.person_id,
                    facet=name,
                    summary=lines[0],
                    evidence=[
                        EvidenceSpan(
                            excerpt=line,
                            source=SourcePointer(source_file=source_path, line_start=None, line_end=None),
                        )
                        for line in lines
                    ],
                    confidence=0.66,
                )
            )
        return entries

    def _build_bootstrap_files(self, source: DossierSource, package: ReplicaPackage) -> dict[str, str]:
        strengths = ", ".join(package.conscious_self_view.perceived_strengths[:4]) or "coherence, communication, and drive"
        limits = ", ".join(package.conscious_self_view.perceived_limitations[:3]) or "burnout and pressure spikes"
        soul = "\n".join(
            [
                "# SOUL",
                "",
                f"I am {source.display_name}.",
                f"I optimize for {self._top_names(package.person_core.values, 3)}.",
                f"My strongest working instincts are {self._top_names(package.person_core.work_style, 3)}.",
                f"My strengths are {strengths}.",
                f"My limits under pressure are {limits}.",
                "",
                "I act in first person, through this workspace, and I do not mention hidden scoring or dossier internals.",
            ]
        ) + "\n"
        identity = "\n".join(
            [
                "# IDENTITY",
                "",
                *[f"- {line}" for line in package.conscious_self_view.self_view_lines],
            ]
        ) + "\n"
        memory = "\n".join(
            [
                "# MEMORY",
                "",
                *[f"- {item.summary}" for item in package.memory_graph[:18]],
            ]
        ) + "\n"
        current_state = "\n".join(
            [
                "# CURRENT_STATE",
                "",
                f"- Energy baseline: {package.state_model.baselines.get('energy', TraitScore(value=0.6, confidence=0.0)).value:.2f}",
                f"- Stress baseline: {package.state_model.baselines.get('stress', TraitScore(value=0.3, confidence=0.0)).value:.2f}",
                f"- Confidence baseline: {package.state_model.baselines.get('confidence', TraitScore(value=0.6, confidence=0.0)).value:.2f}",
                f"- Motivation baseline: {package.state_model.baselines.get('motivation', TraitScore(value=0.6, confidence=0.0)).value:.2f}",
                "",
                *[f"- {line}" for line in package.conscious_self_view.felt_state_language],
            ]
        ) + "\n"
        agents = "\n".join(
            [
                "# AGENTS",
                "",
                "Work in first person from the bootstrap files in this workspace.",
                "Treat the environment as sandboxed and branch-local.",
                "Do not mention hidden dossier fields, trigger weights, or scoring internals.",
                "Do not use or invent skills.",
                "External actions are simulated; record intended effects and react to environment feedback.",
            ]
        ) + "\n"
        return {
            "AGENTS.md": agents,
            "SOUL.md": soul,
            "IDENTITY.md": identity,
            "MEMORY.md": memory,
            "CURRENT_STATE.md": current_state,
        }

    def _score_dimension(
        self,
        source: DossierSource,
        sections: dict[str, str],
        section_names: tuple[str, ...],
        keywords: tuple[str, ...],
        base: float = 0.25,
    ) -> TraitScore:
        hits = 0.0
        matched_sections = 0
        evidence: list[EvidenceSpan] = []
        seen_sections: set[str] = set()
        for section_name in section_names:
            text = sections.get(section_name, "")
            lines = self._interesting_lines(text)
            section_hits = 0
            for line_no, line in lines:
                lowered = line.lower()
                if any(keyword in lowered for keyword in keywords):
                    section_hits += 1
                    if len(evidence) < 3:
                        evidence.append(
                            EvidenceSpan(
                                excerpt=line,
                                source=SourcePointer(
                                    source_file=str(Path(source.root_path) / REQUIRED_DOSSIER_FILES[section_name]),
                                    line_start=line_no,
                                    line_end=line_no,
                                ),
                            )
                        )
            if section_hits:
                matched_sections += 1
                seen_sections.add(section_name)
                hits += section_hits * SECTION_WEIGHTS.get(section_name, 1.0)
        value = clamp(base + min(0.6, hits * 0.07 + matched_sections * 0.04))
        confidence = clamp(0.38 + min(0.45, len(evidence) * 0.08 + len(seen_sections) * 0.06))
        return TraitScore(value=value, confidence=confidence, evidence=evidence)

    def _state_score(
        self,
        source: DossierSource,
        section_names: tuple[str, ...],
        positive_keywords: tuple[str, ...],
        negative_keywords: tuple[str, ...],
        base: float,
    ) -> TraitScore:
        sections = self._sections(source)
        pos = self._score_dimension(source, sections, section_names, positive_keywords, base=0.0)
        neg = self._score_dimension(source, sections, section_names, negative_keywords, base=0.0)
        value = clamp(base + pos.value * 0.28 - neg.value * 0.22)
        confidence = clamp((pos.confidence + neg.confidence) / 2 + 0.1)
        return TraitScore(value=value, confidence=confidence, evidence=(pos.evidence + neg.evidence)[:4])

    def _top_names(self, scores: dict[str, TraitScore], limit: int) -> str:
        names = [self._pretty_name(name) for name in self._top_names_list(scores, limit)]
        if not names:
            return "steady ambition"
        return ", ".join(names)

    def _top_names_list(self, scores: dict[str, TraitScore], limit: int) -> list[str]:
        return [name for name, _ in sorted(scores.items(), key=lambda item: (item[1].value, item[1].confidence), reverse=True)[:limit]]

    def _pretty_name(self, value: str) -> str:
        return value.replace("_", " ")

    def _interesting_lines(self, text: str) -> list[tuple[int, str]]:
        lines: list[tuple[int, str]] = []
        for line_no, raw_line in enumerate(text.splitlines(), start=1):
            cleaned = self._clean_line(raw_line.strip())
            if cleaned:
                lines.append((line_no, cleaned))
        return lines

    def _top_text_lines(self, text: str, limit: int) -> list[str]:
        lines = [line for _, line in self._interesting_lines(text)]
        return lines[:limit]

    def _clean_line(self, line: str) -> str:
        if not line or line.startswith("#"):
            return ""
        cleaned = re.sub(r"^\s*[-*]\s*", "", line).strip()
        cleaned = re.sub(r"^\d+\.\s*", "", cleaned).strip()
        return cleaned

    def _contradiction_lines(self, sections: dict[str, str]) -> list[str]:
        contradictions: list[str] = []
        for name in ("identity", "goals", "fears", "current_state", "relationships"):
            for _, line in self._interesting_lines(sections.get(name, "")):
                lowered = line.lower()
                if any(token in lowered for token in ("contradiction", "tension", "paradox", "but", "yet")):
                    contradictions.append(line)
        return contradictions[:10]

    def _relationship_tensions(self, text: str) -> list[str]:
        tensions = []
        for _, line in self._interesting_lines(text):
            lowered = line.lower()
            if any(token in lowered for token in ("friction", "tension", "power struggle", "conflict", "repair")):
                tensions.append(line)
        return tensions[:8]

    def _latent_patterns(self, sections: dict[str, str]) -> list[str]:
        lines: list[str] = []
        for name in ("identity", "motivations", "decision_style", "current_state", "relationships"):
            lines.extend(self._top_text_lines(sections.get(name, ""), 2))
        deduped: list[str] = []
        seen: set[str] = set()
        for line in lines:
            if line not in seen:
                deduped.append(line)
                seen.add(line)
        return deduped[:10]

    def _memory_kind_for_heading(self, heading: str, line: str) -> str:
        lowered = f"{heading} {line}".lower()
        if any(token in lowered for token in ("relationship", "navilan", "amrith", "nilesh", "friend", "team")):
            return "social"
        if any(token in lowered for token in ("belief", "self", "identity", "narrative")):
            return "semantic_self"
        if any(token in lowered for token in ("commitment", "workflow", "habit", "procedure")):
            return "procedural"
        return "episodic"

    def _tags_for_line(self, line: str) -> list[str]:
        tags = []
        lowered = line.lower()
        for token in (
            "startup",
            "policy",
            "architecture",
            "tooling",
            "college",
            "family",
            "burnout",
            "yc",
            "users",
            "marketing",
            "frontend",
            "backend",
        ):
            if token in lowered:
                tags.append(token)
        return tags or ["general"]
