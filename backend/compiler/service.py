from __future__ import annotations

import asyncio
from collections import Counter, defaultdict
from backend.config import AppConfig, DEFAULT_CONFIG
from backend.compiler.analyzers import SpecialistAnalyzer
from backend.compiler.chunking import Chunker
from backend.compiler.ingest import CorpusIngestor
from backend.compiler.person_dossier import PersonDossierExporter
from backend.compiler.rocketride import RocketRideCorpusAdapter
from backend.compiler.synthesis import ResearchSynthesizer
from backend.schemas import (
    AbilityProfile,
    CompileCorpusRequest,
    CompileCorpusResponse,
    ConsciousSelfView,
    CorpusCreateRequest,
    CorpusRecord,
    CoverageLedger,
    MemoryItem,
    PersonCandidate,
    PersonCore,
    RocketRideCorpusResult,
    RocketRidePersonContext,
    RelationshipAdapters,
    ReplicaPackage,
    RuntimePolicy,
    StateModel,
    StyleProfile,
    SubconsciousDossier,
    TraitScore,
)
from backend.storage import LocalJsonStore
from backend.utils import clamp, read_json, slugify
from backend.runtime.memory_store import MemoryStore


class CorpusCompilerService:
    def __init__(self, store: LocalJsonStore | None = None, config: AppConfig | None = None) -> None:
        self.config = config or DEFAULT_CONFIG
        self.store = store or LocalJsonStore(self.config)
        self.ingestor = CorpusIngestor()
        self.chunker = Chunker(self.config.chunking)
        self.analyzer = SpecialistAnalyzer()
        self.synthesizer = ResearchSynthesizer()
        self.dossier_exporter = PersonDossierExporter()
        self.rocketride = RocketRideCorpusAdapter()
        self.memory_store = MemoryStore(self.store.memory_db_path())

    def create_corpus(self, request: CorpusCreateRequest) -> CorpusRecord:
        corpus = CorpusRecord(
            name=request.name,
            root_path=request.root_path,
            description=request.description,
            target_person=request.target_person,
            metadata=request.metadata,
        )
        self.store.save_corpus(corpus)
        return corpus

    def compile_corpus(self, corpus_id: str, request: CompileCorpusRequest | None = None) -> CompileCorpusResponse:
        request = request or CompileCorpusRequest()
        corpus = self.store.load_corpus(corpus_id)
        messages = self.ingestor.ingest(corpus)
        corpus_dir = self.store.corpus_dir(corpus_id)
        self.store.save_artifact(corpus_dir, "normalized_messages.json", messages)
        self.store.save_artifact(corpus_dir, "signal_inventory.json", self._signal_inventory(messages))

        rocketride_result = self.rocketride.enrich_corpus(corpus, messages, request.rocketride, corpus_dir)
        if rocketride_result is not None:
            self.store.save_artifact(corpus_dir, "rocketride_context.json", rocketride_result)

        person_candidates = self._rank_people(messages, request.target_person or corpus.target_person, rocketride_result)
        global_chunks, coverage = self.chunker.build_chunks(corpus.corpus_id, messages)
        self.store.save_artifact(corpus_dir, "chunks.json", global_chunks)
        self.store.save_artifact(corpus_dir, "coverage.json", coverage)

        compiled_person_ids: list[str] = []
        for candidate in person_candidates:
            if request.target_person and slugify(candidate.display_name) != slugify(request.target_person):
                if slugify(candidate.display_name) != slugify(request.deep_target_person or ""):
                    continue
            package = self._compile_person(
                corpus,
                candidate.display_name,
                messages,
                coverage,
                self._rocket_context_for_person(candidate.display_name, rocketride_result),
            )
            self.store.save_replica_package(package)
            compiled_person_ids.append(candidate.display_name)

        self.store.save_artifact(corpus_dir, "persons.json", person_candidates)
        return CompileCorpusResponse(
            corpus=corpus,
            persons=person_candidates,
            compiled_person_ids=compiled_person_ids,
            coverage=coverage,
            rocketride=rocketride_result,
        )

    def list_persons(self, corpus_id: str) -> list[PersonCandidate]:
        path = self.store.corpus_dir(corpus_id) / "persons.json"
        if not path.exists():
            return []
        return [PersonCandidate.model_validate(item) for item in read_json(path)]

    def _rank_people(
        self,
        messages,
        preferred_target: str | None,
        rocketride_result: RocketRideCorpusResult | None = None,
    ) -> list[PersonCandidate]:
        human_messages = [message for message in messages if str(message.metadata.get("signal_type", "chat")) in {"chat", "interview", "transcript"}]
        counts = Counter(message.author for message in human_messages if message.author and message.author not in {"unknown", "calendar", "interviewer"})
        mentions = Counter()
        decision_words = ("decide", "ship", "need", "must", "blocker", "priority")
        person_messages = defaultdict(list)
        rocket_contexts = {
            slugify(context.display_name): context
            for context in (rocketride_result.people if rocketride_result and rocketride_result.used else [])
        }
        tracked_names = set(counts) | {context.display_name for context in rocket_contexts.values()}
        for message in human_messages:
            person_messages[message.author].append(message)
            for name in tracked_names:
                if name != message.author and name.lower() in message.content.lower():
                    mentions[name] += 1

        candidates: list[PersonCandidate] = []
        max_count = max(counts.values() or [1])
        ordered_people = {person: person for person in counts}
        for context in rocket_contexts.values():
            ordered_people.setdefault(context.display_name, context.display_name)
        for person in ordered_people.values():
            count = counts.get(person, 0)
            authored = person_messages[person]
            decision_involvement = sum(any(word in message.content.lower() for word in decision_words) for message in authored) / max(1, count)
            centrality = (count / max_count) * 0.7 + min(1.0, mentions[person] / max(1, len(messages))) * 0.3
            cross_reference = min(1.0, mentions[person] / max(1, len(messages) / 10))
            preferred_boost = 0.2 if preferred_target and slugify(person) == slugify(preferred_target) else 0.0
            rocket_context = rocket_contexts.get(slugify(person))
            rocket_boost = (rocket_context.confidence * 0.16) if rocket_context else 0.0
            deployment_bonus = 0.05 if rocket_context and rocket_context.deployment_recommendation else 0.0
            evidence = []
            for message in authored[:2]:
                from backend.schemas import EvidenceSpan
                evidence.append(
                    EvidenceSpan(
                        message_ids=[message.message_id],
                        excerpt=message.content[:200],
                        source=message.source,
                    )
                )
            if rocket_context:
                from backend.schemas import EvidenceSpan

                evidence.append(
                    EvidenceSpan(
                        excerpt=rocket_context.summary[:200],
                        source={"source_file": "rocketride_context.json"},
                    )
                )
            candidates.append(
                PersonCandidate(
                    person_id=rocket_context.person_id if rocket_context else slugify(person),
                    display_name=rocket_context.display_name if rocket_context else person,
                    rank_score=clamp(
                        0.45 * (count / max_count)
                        + 0.25 * centrality
                        + 0.2 * decision_involvement
                        + 0.1 * cross_reference
                        + preferred_boost
                        + rocket_boost
                        + deployment_bonus
                    ),
                    message_count=count,
                    centrality_score=centrality if count else clamp(rocket_boost),
                    decision_involvement_score=decision_involvement if count else clamp(rocket_boost * 0.9),
                    cross_reference_score=cross_reference if count else clamp(rocket_boost * 0.8),
                    evidence=evidence,
                )
            )
        return sorted(candidates, key=lambda item: (-item.rank_score, -item.message_count, item.display_name))

    def _compile_person(
        self,
        corpus: CorpusRecord,
        display_name: str,
        messages,
        coverage: CoverageLedger,
        rocket_context: RocketRidePersonContext | None = None,
    ) -> ReplicaPackage:
        person_messages = self._select_person_messages(corpus, display_name, messages, rocket_context)
        person_chunks, _ = self.chunker.build_chunks(corpus.corpus_id, person_messages, person_id=display_name)
        findings = asyncio.run(self._run_findings(person_chunks, person_messages, display_name))
        evidence_index = self.synthesizer.build_evidence_index(display_name, findings)
        held_out_examples = self.synthesizer.build_held_out_examples(display_name, person_messages)
        memories = [memory for finding in findings for memory in finding.memories]
        memories.extend(self._rocketride_memories(display_name, rocket_context))
        person_core = self._build_person_core(display_name, findings)
        ability_profile = self._build_ability_profile(display_name, findings)
        relationship_adapters = self._build_relationship_adapters(display_name, findings)
        state_model = self._build_state_model(display_name, findings)
        style_profile = self._build_style_profile(display_name, findings)
        conscious_self_view = self._build_conscious_self_view(display_name, person_core, style_profile, state_model)
        subconscious_dossier = self._build_subconscious_dossier(display_name, person_core, state_model, findings)
        synthesis_report = self.synthesizer.build_synthesis_report(display_name, person_core, findings, person_messages)
        self._apply_rocket_context(
            person_core=person_core,
            ability_profile=ability_profile,
            conscious_self_view=conscious_self_view,
            subconscious_dossier=subconscious_dossier,
            synthesis_report=synthesis_report,
            rocket_context=rocket_context,
        )
        memory_edges = self.synthesizer.build_memory_edges(display_name, memories)
        runtime_policy = RuntimePolicy(
            person_id=display_name,
            default_strategy_overlays={
                "safe_mvp": {"scope_cut_bias": 0.3, "risk_suppression": 0.25, "reflection_bonus": 0.15},
                "speed_first": {"scope_cut_bias": 0.45, "risk_acceptance": 0.25, "visible_progress_reward": 0.35},
                "architecture_first": {"planning_horizon": 0.4, "technical_debt_aversion": 0.4},
            },
            loop_rules=[
                "Subconscious layer updates before each visible response.",
                "Conscious layer never receives raw hidden metrics.",
                "All branch runs remain isolated.",
                "Held-out examples are reserved for evaluator use and not shown to the conscious runtime layer.",
            ],
        )
        package = ReplicaPackage(
            person_core=person_core,
            ability_profile=ability_profile,
            relationship_adapters=relationship_adapters,
            state_model=state_model,
            style_profile=style_profile,
            memory_graph=memories or self._fallback_memories(display_name, person_messages),
            conscious_self_view=conscious_self_view,
            subconscious_dossier=subconscious_dossier,
            runtime_policy=runtime_policy,
            synthesis_report=synthesis_report,
            evidence_index=evidence_index,
            held_out_examples=held_out_examples,
            memory_edges=memory_edges,
        )
        replica_dir = self.store.replica_dir(display_name)
        self.store.save_artifact(replica_dir, "findings.json", findings)
        self.store.save_artifact(replica_dir, "person_chunks.json", person_chunks)
        self.store.save_artifact(replica_dir, "coverage_ledger.json", coverage)
        if rocket_context is not None:
            self.store.save_artifact(replica_dir, "rocketride_context.json", rocket_context)
        self.store.save_person_dossier(display_name, self.dossier_exporter.build(package, findings, person_messages))
        self.memory_store.replace_person_memory(display_name, package.memory_graph, package.memory_edges)
        return package

    def _rocket_context_for_person(
        self,
        person_id: str,
        rocketride_result: RocketRideCorpusResult | None,
    ) -> RocketRidePersonContext | None:
        if not rocketride_result or not rocketride_result.used:
            return None
        target = slugify(person_id)
        for context in rocketride_result.people:
            if slugify(context.display_name) == target or slugify(context.person_id) == target:
                return context
        return None

    def _select_person_messages(
        self,
        corpus: CorpusRecord,
        display_name: str,
        messages,
        rocket_context: RocketRidePersonContext | None = None,
    ) -> list:
        selected = []
        seen: set[str] = set()
        person_slug = slugify(display_name)
        for message in messages:
            relevant = message.author == display_name or (
                str(message.metadata.get("signal_type", "chat")) in {"work_artifact", "calendar", "adjacent_text", "transcript"}
                and (
                    display_name.lower() in message.content.lower()
                    or (corpus.target_person and slugify(corpus.target_person) == person_slug)
                )
            )
            if relevant and message.message_id not in seen:
                selected.append(message)
                seen.add(message.message_id)
        if rocket_context is not None:
            for message in messages:
                if message.message_id in seen:
                    continue
                if display_name.lower() in message.content.lower():
                    selected.append(message)
                    seen.add(message.message_id)
        return selected

    async def _run_findings(self, person_chunks, person_messages, display_name: str):
        index = {message.message_id: message for message in person_messages}
        tasks = []
        for chunk in person_chunks:
            chunk_messages = [index[mid] for mid in chunk.message_ids if mid in index]
            tasks.append(self.analyzer.analyze_chunk(chunk, chunk_messages, display_name))
        all_findings = []
        for chunk_findings in await asyncio.gather(*tasks):
            all_findings.extend(chunk_findings)
        return all_findings

    def _build_person_core(self, person_id: str, findings) -> PersonCore:
        traits = self._merge_trait_scores(findings, {"directness", "curiosity", "visible_progress_bias", "scope_cutting_bias"})
        values = self._merge_trait_scores(findings, {"speed", "craft", "truth", "autonomy"})
        fears = self._merge_trait_scores(findings, {"fear_of_failure"})
        work_style = self._merge_trait_scores(
            findings,
            {
                "visible_progress_bias",
                "scope_cutting_bias",
                "help_seeking_delay",
                "overengineering_tendency",
                "api_design",
                "quality_focus",
                "debugging",
                "architecture",
                "review_rigor",
                "collaboration_drive",
            },
        )
        identity = [
            f"I am {person_id}, and I act through the patterns observed in this corpus.",
            "I carry a stable identity narrative shaped by repeated choices, relationships, and remembered successes or failures.",
        ]
        contradictions = [item for finding in findings for item in finding.contradictions]
        return PersonCore(
            person_id=person_id,
            display_name=person_id,
            identity_narrative=identity,
            traits=traits,
            values=values,
            fears=fears,
            work_style=work_style,
            contradictions=contradictions,
        )

    def _build_ability_profile(self, person_id: str, findings) -> AbilityProfile:
        linguistic = next((finding for finding in findings if finding.role == "linguistic_style"), None)
        work = next((finding for finding in findings if finding.role == "work_behavior"), None)
        reasoning_base = linguistic.metrics.get("avg_message_tokens", 8) / 20 if linguistic else 0.45
        directness = linguistic.attributes.get("directness").value if linguistic and "directness" in linguistic.attributes else 0.5
        work_bias = work.attributes.get("overengineering_tendency").value if work and "overengineering_tendency" in work.attributes else 0.45
        debugging_bias = work.attributes.get("debugging").value if work and "debugging" in work.attributes else 0.45
        quality_bias = work.attributes.get("quality_focus").value if work and "quality_focus" in work.attributes else 0.45
        api_bias = work.attributes.get("api_design").value if work and "api_design" in work.attributes else 0.45
        architecture_bias = work.attributes.get("architecture").value if work and "architecture" in work.attributes else 0.45
        collaboration_bias = work.attributes.get("collaboration_drive").value if work and "collaboration_drive" in work.attributes else 0.45
        review_bias = work.attributes.get("review_rigor").value if work and "review_rigor" in work.attributes else 0.45
        abilities = {
            "verbal_reasoning": TraitScore(value=clamp(0.35 + reasoning_base), confidence=0.5, evidence=[]),
            "systems_thinking": TraitScore(value=clamp(0.3 + architecture_bias * 0.35 + api_bias * 0.25 + work_bias * 0.15), confidence=0.46, evidence=[]),
            "planning_depth": TraitScore(value=clamp(0.3 + work_bias * 0.32 + quality_bias * 0.18 + architecture_bias * 0.12), confidence=0.45, evidence=[]),
            "emotional_intelligence": TraitScore(value=clamp(0.3 + (1 - directness) * 0.2 + 0.3), confidence=0.4, evidence=[]),
            "debugging": TraitScore(value=clamp(0.28 + debugging_bias * 0.55), confidence=0.44, evidence=[]),
            "api_design": TraitScore(value=clamp(0.28 + api_bias * 0.5), confidence=0.43, evidence=[]),
            "collaboration": TraitScore(value=clamp(0.28 + collaboration_bias * 0.5), confidence=0.43, evidence=[]),
        }
        skills = {
            "writing": TraitScore(value=clamp(0.4 + reasoning_base * 0.5), confidence=0.5, evidence=[]),
            "research": TraitScore(value=clamp(0.35 + work_bias * 0.2 + quality_bias * 0.15 + architecture_bias * 0.12), confidence=0.45, evidence=[]),
            "testing": TraitScore(value=clamp(0.25 + quality_bias * 0.55), confidence=0.42, evidence=[]),
            "reviewing": TraitScore(value=clamp(0.22 + review_bias * 0.55), confidence=0.41, evidence=[]),
        }
        return AbilityProfile(person_id=person_id, abilities=abilities, skills=skills)

    def _build_relationship_adapters(self, person_id: str, findings) -> RelationshipAdapters:
        adapters: dict[str, dict[str, TraitScore]] = {}
        for finding in findings:
            if finding.role != "relationship_modeling":
                continue
            for relation, metrics in finding.relationships.items():
                relation_map = adapters.setdefault(relation, {})
                for metric_name, metric_value in metrics.items():
                    relation_map[metric_name] = TraitScore(value=metric_value, confidence=0.52, evidence=[])
        return RelationshipAdapters(person_id=person_id, adapters=adapters)

    def _build_state_model(self, person_id: str, findings) -> StateModel:
        dynamic = self._merge_trait_scores(findings, {"stress", "energy", "confidence", "motivation"})
        baselines = {
            "energy": dynamic.get("energy", TraitScore(value=0.6, confidence=0.35, evidence=[])),
            "stress": dynamic.get("stress", TraitScore(value=0.35, confidence=0.35, evidence=[])),
            "confidence": dynamic.get("confidence", TraitScore(value=0.55, confidence=0.35, evidence=[])),
            "motivation": dynamic.get("motivation", TraitScore(value=0.65, confidence=0.35, evidence=[])),
            "empathy_available": TraitScore(value=0.58, confidence=0.3, evidence=[]),
            "focus": TraitScore(value=0.57, confidence=0.3, evidence=[]),
            "burnout": TraitScore(value=0.22, confidence=0.25, evidence=[]),
        }
        dynamics = {
            "stress_reactivity": TraitScore(value=0.62, confidence=0.4, evidence=[]),
            "stress_recovery": TraitScore(value=0.44, confidence=0.35, evidence=[]),
            "energy_depletion": TraitScore(value=0.51, confidence=0.35, evidence=[]),
            "energy_recovery": TraitScore(value=0.36, confidence=0.35, evidence=[]),
            "confidence_gain": TraitScore(value=0.42, confidence=0.35, evidence=[]),
            "confidence_drop": TraitScore(value=0.48, confidence=0.35, evidence=[]),
            "burnout_accumulation": TraitScore(value=0.34, confidence=0.35, evidence=[]),
            "burnout_recovery": TraitScore(value=0.24, confidence=0.35, evidence=[]),
            "help_seeking_threshold": TraitScore(value=0.58, confidence=0.35, evidence=[]),
            "defensiveness_threshold": TraitScore(value=0.46, confidence=0.35, evidence=[]),
        }
        return StateModel(person_id=person_id, baselines=baselines, dynamics=dynamics)

    def _build_style_profile(self, person_id: str, findings) -> StyleProfile:
        style_metrics = {}
        patterns = ["The main thing is", "I need", "This should", "We need to"]
        for finding in findings:
            if finding.role == "linguistic_style":
                for metric_name, metric_value in finding.metrics.items():
                    style_metrics[metric_name] = TraitScore(value=clamp(metric_value / 10 if metric_name == "avg_message_tokens" else metric_value), confidence=0.5, evidence=[])
        return StyleProfile(person_id=person_id, style=style_metrics, favorite_patterns=patterns)

    def _build_conscious_self_view(self, person_id: str, person_core: PersonCore, style_profile: StyleProfile, state_model: StateModel) -> ConsciousSelfView:
        values = sorted(person_core.values.items(), key=lambda item: item[1].value, reverse=True)
        strengths = [name.replace("_", " ") for name, score in person_core.traits.items() if score.value >= 0.55]
        limitations = [name.replace("_", " ") for name, score in person_core.work_style.items() if score.value >= 0.6][:3]
        return ConsciousSelfView(
            person_id=person_id,
            self_view_lines=[
                f"I think of myself as someone who values {', '.join(name for name, _ in values[:3]) or 'clarity and momentum'}.",
                "I explain my choices through goals, pressure, relationships, and what feels possible right now.",
            ],
            perceived_strengths=strengths or ["directness", "curiosity"],
            perceived_limitations=limitations or ["patience under pressure"],
            felt_state_language=[
                "I feel pressure when progress stalls.",
                "I can tell when my energy is dipping.",
                "I notice when I become more blunt or narrowed in focus.",
            ],
        )

    def _build_subconscious_dossier(self, person_id: str, person_core: PersonCore, state_model: StateModel, findings) -> SubconsciousDossier:
        hidden_drivers = {}
        hidden_drivers.update(person_core.values)
        hidden_drivers.update(person_core.fears)
        triggers = {
            "status_threat": TraitScore(value=0.44, confidence=0.35, evidence=[]),
            "ambiguity_pressure": TraitScore(value=0.62, confidence=0.35, evidence=[]),
            "blocked_progress": TraitScore(value=0.71, confidence=0.4, evidence=[]),
        }
        latent_patterns = [
            "Under pressure, visible progress can crowd out deeper reflection.",
            "Contradictions between self-story and actual behavior should bias state updates, not be surfaced directly.",
        ]
        relationship_tensions = [
            "Trust modulates warmth, defensiveness, and disclosure.",
            "Perceived criticism raises defensiveness faster than the conscious layer admits.",
        ]
        state_schema = {
            "baselines": {name: score.value for name, score in state_model.baselines.items()},
            "dynamics": {name: score.value for name, score in state_model.dynamics.items()},
            "hidden_variables": ["urgency", "defensiveness", "perceived_support", "morale"],
        }
        return SubconsciousDossier(
            person_id=person_id,
            hidden_drivers=hidden_drivers,
            latent_patterns=latent_patterns,
            contradictions=person_core.contradictions,
            triggers=triggers,
            relationship_tensions=relationship_tensions,
            state_schema=state_schema,
        )

    def load_replica(self, person_id: str) -> ReplicaPackage:
        return self.store.load_replica_package(person_id)

    def _signal_inventory(self, messages) -> dict[str, int]:
        inventory = defaultdict(int)
        for message in messages:
            inventory[str(message.metadata.get("signal_type", "chat"))] += 1
            artifact_kind = message.metadata.get("artifact_kind")
            if artifact_kind:
                inventory[f"artifact_kind:{artifact_kind}"] += 1
        return dict(inventory)

    def _merge_trait_scores(self, findings, names: set[str]) -> dict[str, TraitScore]:
        buckets: dict[str, list[TraitScore]] = defaultdict(list)
        for finding in findings:
            for name, score in finding.attributes.items():
                if name in names:
                    buckets[name].append(score)
        merged: dict[str, TraitScore] = {}
        for name in names:
            items = buckets.get(name)
            if not items:
                continue
            merged[name] = TraitScore(
                value=sum(item.value for item in items) / len(items),
                confidence=sum(item.confidence for item in items) / len(items),
                evidence=[evidence for item in items for evidence in item.evidence][:4],
                notes="Merged across chunk analyzers.",
            )
        return merged

    def _apply_rocket_context(
        self,
        *,
        person_core: PersonCore,
        ability_profile: AbilityProfile,
        conscious_self_view: ConsciousSelfView,
        subconscious_dossier: SubconsciousDossier,
        synthesis_report,
        rocket_context: RocketRidePersonContext | None,
    ) -> None:
        if rocket_context is None:
            return

        self._append_unique(
            person_core.identity_narrative,
            f"Across the chat history, a stable read on me is: {rocket_context.summary}",
        )
        for strength in rocket_context.strengths[:3]:
            self._append_unique(conscious_self_view.perceived_strengths, strength)
        for risk in rocket_context.risks[:3]:
            self._append_unique(conscious_self_view.perceived_limitations, risk)
            self._append_unique(subconscious_dossier.latent_patterns, f"A recurring risk pattern is {risk}.")
        for relationship in rocket_context.relationships[:3]:
            self._append_unique(synthesis_report.dynamic_patterns, f"Relationship read: {relationship}")
        if rocket_context.deployment_recommendation:
            self._append_unique(
                synthesis_report.research_notes,
                f"Deployment read from chat-log analysis: {rocket_context.deployment_recommendation}",
            )
        self._boost_abilities_from_context(ability_profile, rocket_context)

    def _boost_abilities_from_context(self, ability_profile: AbilityProfile, rocket_context: RocketRidePersonContext) -> None:
        keyword_map = {
            "build": "systems_thinking",
            "technical": "systems_thinking",
            "system": "systems_thinking",
            "code": "api_design",
            "engineering": "api_design",
            "debug": "debugging",
            "review": "reviewing",
            "write": "writing",
            "narrative": "writing",
            "outreach": "collaboration",
            "market": "collaboration",
            "research": "research",
            "test": "testing",
        }
        for strength in rocket_context.strengths:
            lowered = strength.lower()
            for keyword, ability_name in keyword_map.items():
                if keyword not in lowered:
                    continue
                bucket = ability_profile.abilities if ability_name in ability_profile.abilities else ability_profile.skills
                if ability_name not in bucket:
                    continue
                current = bucket[ability_name]
                bucket[ability_name] = TraitScore(
                    value=clamp(current.value + 0.08 * rocket_context.confidence),
                    confidence=clamp(max(current.confidence, 0.56)),
                    evidence=current.evidence,
                    notes="Boosted with RocketRide chat-log context.",
                )

    def _fallback_memories(self, person_id: str, person_messages) -> list[MemoryItem]:
        memories = []
        for message in person_messages[:3]:
            memories.append(
                MemoryItem(
                    person_id=person_id,
                    kind="semantic_self",
                    summary=message.content,
                    salience=0.45,
                    tags=["fallback", "self"],
                    participants=[person_id],
                    relationship=str(message.metadata.get("relationship") or message.recipient or "peer"),
                    evidence=[],
                )
            )
        return memories

    def _rocketride_memories(
        self,
        person_id: str,
        rocket_context: RocketRidePersonContext | None,
    ) -> list[MemoryItem]:
        if rocket_context is None:
            return []
        memories = [
            MemoryItem(
                person_id=person_id,
                kind="semantic_self",
                summary=rocket_context.summary,
                salience=clamp(0.45 + rocket_context.confidence * 0.35),
                tags=["rocketride", "chat_log_context"],
                participants=[person_id],
            )
        ]
        for strength in rocket_context.strengths[:2]:
            memories.append(
                MemoryItem(
                    person_id=person_id,
                    kind="procedural",
                    summary=f"I am repeatedly read as strong at {strength}.",
                    salience=clamp(0.35 + rocket_context.confidence * 0.25),
                    tags=["rocketride", "strength"],
                    participants=[person_id],
                )
            )
        for risk in rocket_context.risks[:2]:
            memories.append(
                MemoryItem(
                    person_id=person_id,
                    kind="semantic_self",
                    summary=f"A recurring failure mode is {risk}.",
                    salience=clamp(0.3 + rocket_context.confidence * 0.2),
                    tags=["rocketride", "risk"],
                    participants=[person_id],
                )
            )
        return memories

    def _append_unique(self, bucket: list[str], value: str) -> None:
        cleaned = value.strip()
        if cleaned and cleaned not in bucket:
            bucket.append(cleaned)
