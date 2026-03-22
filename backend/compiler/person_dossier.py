from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re

from backend.schemas import AnalyzerFinding, EvidenceSpan, MemoryItem, NormalizedMessage, ReplicaPackage, TraitScore


class PersonDossierExporter:
    def build(
        self,
        package: ReplicaPackage,
        findings: list[AnalyzerFinding],
        person_messages: list[NormalizedMessage],
    ) -> dict[str, str]:
        return {
            "IDENTITY.md": self._identity(package, findings, person_messages),
            "VALUES.md": self._values(package),
            "GOALS.md": self._goals(package, person_messages),
            "FEARS.md": self._fears(package),
            "MOTIVATIONS.md": self._motivations(package),
            "CONSTRAINTS.md": self._constraints(package),
            "DECISION_STYLE.md": self._decision_style(package),
            "RELATIONSHIPS.md": self._relationships_with_messages(package, person_messages),
            "COMMUNICATION_STYLE.md": self._communication_style(package, findings, person_messages),
            "CURRENT_STATE.md": self._current_state(package, person_messages),
            "MEMORY.md": self._memory(package),
        }

    def _identity(
        self,
        package: ReplicaPackage,
        findings: list[AnalyzerFinding],
        person_messages: list[NormalizedMessage],
    ) -> str:
        core = package.person_core
        top_traits = self._top_scored(core.traits, 4)
        top_work = self._top_scored(core.work_style, 4)
        top_values = self._top_scored(core.values, 3)
        meaningful = self._key_messages(person_messages, 8)
        lines = ["# IDENTITY", "", "## Summary"]
        for line in core.identity_narrative:
            lines.append(f"- {line}")
        if top_traits:
            lines.append(f"- Repeated trait signals cluster around {self._name_list(top_traits)}.")
        if top_work:
            lines.append(f"- In work settings this person tends to show {self._name_list(top_work)}.")
        lines.extend(["", "## Explicit evidence"])
        lines.extend(self._message_lines(meaningful[:6]) or self._evidence_lines(self._collect_evidence(*core.traits.values(), *core.work_style.values()), 8))
        lines.extend(["", "## Strongly implied patterns"])
        for item in package.synthesis_report.stable_patterns + package.synthesis_report.dynamic_patterns:
            lines.append(f"- {item}")
        if top_values:
            lines.append(f"- Their self-story is pulled most strongly by {self._name_list(top_values)}.")
        if core.contradictions:
            lines.extend(["", "## Identity tensions / contradictions"])
            for item in core.contradictions:
                lines.append(f"- {item}")
        lines.extend(["", "## Context-specific faces"])
        for relation, metrics in sorted(self._relationship_views(package, person_messages).items()):
            directional = []
            for metric_name, score in sorted(metrics.items(), key=lambda item: item[1], reverse=True):
                if score >= 0.55:
                    directional.append(metric_name.replace("_", " "))
            description = ", ".join(directional) if directional else "small but noticeable adaptation"
            lines.append(f"- With {relation}, this person tends to shift toward {description}.")
        lines.extend(["", "## Simulation notes"])
        lines.append("- Simulate this person as someone whose stable identity has to coexist with changing pressure, energy, and confidence.")
        if person_messages:
            lines.append(f"- The current corpus includes {len(person_messages)} directly relevant messages, so the identity should feel grounded in repeated behavior rather than a single quote.")
        return "\n".join(lines) + "\n"

    def _values(self, package: ReplicaPackage) -> str:
        values = self._top_score_pairs(package.person_core.values, 8)
        lines = ["# VALUES", "", "## Summary"]
        if values:
            for name, score in values[:5]:
                lines.append(f"- {self._title(name)} is a strong value signal ({score.value:.2f}, confidence {score.confidence:.2f}).")
        else:
            lines.append("- Values are weakly observed in this corpus and should be treated cautiously.")
        lines.extend(["", "## Explicit evidence"])
        lines.extend(self._score_evidence_lines(package.person_core.values, 8))
        lines.extend(["", "## Repeated praise patterns"])
        for line in package.synthesis_report.stable_patterns or ["The person repeatedly praises what aligns with their strongest values."]:
            lines.append(f"- {line}")
        lines.extend(["", "## Value tensions / contradictions"])
        if package.person_core.contradictions:
            for item in package.person_core.contradictions:
                lines.append(f"- {item}")
        else:
            lines.append("- No major value contradiction was strong enough to preserve explicitly.")
        return "\n".join(lines) + "\n"

    def _goals(self, package: ReplicaPackage, person_messages: list[NormalizedMessage]) -> str:
        values = [self._title(name) for name, _ in self._top_score_pairs(package.person_core.values, 3)]
        work = [self._title(name) for name, _ in self._top_score_pairs(package.person_core.work_style, 3)]
        latest = [message.content.strip() for message in self._key_messages(person_messages, 12)]
        lines = ["# GOALS", "", "## Summary"]
        if values or work:
            lines.append(f"- Near-term goals appear to be shaped by {', '.join(values + work[:2])}.")
        else:
            lines.append("- Near-term goals are only weakly recoverable from the available material.")
        lines.extend(["", "## Inferred goal stack"])
        for item in package.synthesis_report.summary:
            lines.append(f"- {item}")
        if latest:
            lines.extend(["", "## Recent signals"])
            for item in latest[:6]:
                lines.append(f"- {item}")
        lines.extend(["", "## Goal tensions"])
        contradictions = package.person_core.contradictions or ["Goals compete with state limits, relationship pressure, and ambiguity."]
        for item in contradictions:
            lines.append(f"- {item}")
        return "\n".join(lines) + "\n"

    def _fears(self, package: ReplicaPackage) -> str:
        fears = self._top_score_pairs(package.person_core.fears, 8)
        triggers = self._top_score_pairs(package.subconscious_dossier.triggers, 8)
        lines = ["# FEARS", "", "## Summary"]
        if fears:
            for name, score in fears[:4]:
                lines.append(f"- {self._title(name)} is present as a fear signal ({score.value:.2f}, confidence {score.confidence:.2f}).")
        else:
            lines.append("- Explicit fear language is limited, so fears are reconstructed mostly from triggers and contradictions.")
        lines.extend(["", "## Trigger map"])
        for name, score in triggers[:5]:
            lines.append(f"- {self._title(name)}: {score.value:.2f} with confidence {score.confidence:.2f}.")
        lines.extend(["", "## Evidence"])
        lines.extend(self._score_evidence_lines(package.person_core.fears, 6))
        if package.person_core.contradictions:
            lines.extend(["", "## Fear-linked contradictions"])
            for item in package.person_core.contradictions:
                lines.append(f"- {item}")
        return "\n".join(lines) + "\n"

    def _motivations(self, package: ReplicaPackage) -> str:
        drivers = self._top_score_pairs(package.subconscious_dossier.hidden_drivers, 8)
        strengths = package.conscious_self_view.perceived_strengths
        lines = ["# MOTIVATIONS", "", "## Summary"]
        for line in package.conscious_self_view.self_view_lines:
            lines.append(f"- {line}")
        if strengths:
            lines.append(f"- The conscious layer wants to act through strengths like {', '.join(strengths[:4])}.")
        lines.extend(["", "## Hidden drivers"])
        for name, score in drivers[:6]:
            lines.append(f"- {self._title(name)}: {score.value:.2f} with confidence {score.confidence:.2f}.")
        lines.extend(["", "## Latent patterns"])
        for item in package.subconscious_dossier.latent_patterns:
            lines.append(f"- {item}")
        return "\n".join(lines) + "\n"

    def _constraints(self, package: ReplicaPackage) -> str:
        baselines = package.state_model.baselines
        dynamics = package.state_model.dynamics
        lines = ["# CONSTRAINTS", "", "## Summary"]
        lines.append(f"- Baseline stress is {baselines.get('stress', TraitScore(value=0.0, confidence=0.0)).value:.2f}.")
        lines.append(f"- Baseline energy is {baselines.get('energy', TraitScore(value=0.0, confidence=0.0)).value:.2f}.")
        lines.append(f"- Burnout load is {baselines.get('burnout', TraitScore(value=0.0, confidence=0.0)).value:.2f}.")
        lines.extend(["", "## Structural constraints"])
        for name, score in self._top_score_pairs(dynamics, 6):
            if name in {"stress_reactivity", "energy_depletion", "help_seeking_threshold", "defensiveness_threshold", "burnout_accumulation"}:
                lines.append(f"- {self._title(name)}: {score.value:.2f} with confidence {score.confidence:.2f}.")
        if package.subconscious_dossier.relationship_tensions:
            lines.extend(["", "## Relationship constraints"])
            for item in package.subconscious_dossier.relationship_tensions:
                lines.append(f"- {item}")
        return "\n".join(lines) + "\n"

    def _decision_style(self, package: ReplicaPackage) -> str:
        lines = ["# DECISION_STYLE", "", "## Summary"]
        for name, score in self._top_score_pairs(package.person_core.work_style, 8):
            lines.append(f"- {self._title(name)} influences decisions at {score.value:.2f} confidence-weighted strength.")
        lines.extend(["", "## Ability signals"])
        for name, score in self._top_score_pairs(package.ability_profile.abilities, 6):
            lines.append(f"- {self._title(name)}: {score.value:.2f}.")
        lines.extend(["", "## Runtime policy implications"])
        for item in package.runtime_policy.loop_rules:
            lines.append(f"- {item}")
        return "\n".join(lines) + "\n"

    def _relationships_with_messages(self, package: ReplicaPackage, person_messages: list[NormalizedMessage]) -> str:
        social_memories = [memory for memory in package.memory_graph if memory.kind == "social" and self._is_meaningful_text(memory.summary)]
        grouped: dict[str, list[MemoryItem]] = defaultdict(list)
        for memory in social_memories:
            grouped[memory.relationship or "group"].append(memory)
        inferred = self._relationship_views(package, person_messages)
        lines = ["# RELATIONSHIPS", "", "## Summary"]
        if grouped or inferred:
            lines.append(f"- Relationship context is observed across {max(len(grouped), len(inferred))} recurring relationship buckets.")
        else:
            lines.append("- Relationship context is sparse and should be treated as provisional.")
        lines.extend(["", "## Relationship adapters"])
        for relation, metrics in sorted(inferred.items()):
            metrics_text = ", ".join(
                f"{self._title(name)}={score:.2f}" for name, score in sorted(metrics.items(), key=lambda item: item[1], reverse=True)
            )
            lines.append(f"- {relation}: {metrics_text or 'no strong adapter signals'}")
        lines.extend(["", "## Relationship memories"])
        if social_memories:
            for relation, memories in sorted(grouped.items()):
                lines.append(f"### {relation}")
                for memory in memories[:4]:
                    lines.append(f"- {memory.summary}")
        elif inferred:
            for relation in sorted(inferred):
                lines.append(f"### {relation}")
                for message in self._messages_for_relationship(person_messages, relation)[:4]:
                    lines.append(f"- {message.content.strip()}")
        else:
            lines.append("- No social memories were extracted.")
        return "\n".join(lines) + "\n"

    def _communication_style(
        self,
        package: ReplicaPackage,
        findings: list[AnalyzerFinding],
        person_messages: list[NormalizedMessage],
    ) -> str:
        lines = ["# COMMUNICATION_STYLE", "", "## Summary"]
        for name, score in self._top_score_pairs(package.person_core.traits, 5):
            lines.append(f"- {self._title(name)}: {score.value:.2f} (confidence {score.confidence:.2f}).")
        if package.style_profile.favorite_patterns:
            lines.append(f"- Favorite recurring patterns include: {', '.join(package.style_profile.favorite_patterns)}.")
        lines.extend(["", "## Style metrics"])
        for name, score in self._top_score_pairs(package.style_profile.style, 8):
            lines.append(f"- {self._title(name)}: {score.value:.2f}.")
        lines.extend(["", "## Representative examples"])
        for message in self._key_messages(person_messages, 10)[:6]:
            lines.append(f"- {message.author}: {message.content[:220]}")
        lines.extend(["", "## Analyzer notes"])
        for finding in findings:
            if finding.role == "linguistic_style":
                lines.append(f"- {finding.summary}")
        return "\n".join(lines) + "\n"

    def _current_state(self, package: ReplicaPackage, person_messages: list[NormalizedMessage]) -> str:
        baselines = package.state_model.baselines
        lines = ["# CURRENT_STATE", "", "## Snapshot"]
        lines.append(f"- Stress: {baselines.get('stress', TraitScore(value=0.0, confidence=0.0)).value:.2f}")
        lines.append(f"- Energy: {baselines.get('energy', TraitScore(value=0.0, confidence=0.0)).value:.2f}")
        lines.append(f"- Confidence: {baselines.get('confidence', TraitScore(value=0.0, confidence=0.0)).value:.2f}")
        lines.append(f"- Motivation: {baselines.get('motivation', TraitScore(value=0.0, confidence=0.0)).value:.2f}")
        lines.append(f"- Burnout: {baselines.get('burnout', TraitScore(value=0.0, confidence=0.0)).value:.2f}")
        lines.extend(["", "## Conscious felt-state language"])
        for item in package.conscious_self_view.felt_state_language:
            lines.append(f"- {item}")
        lines.extend(["", "## Dynamic patterns"])
        for item in package.synthesis_report.dynamic_patterns:
            lines.append(f"- {item}")
        recent = [message.content.strip() for message in self._key_messages(person_messages, 12)]
        if recent:
            lines.extend(["", "## Recent evidence"])
            for item in recent[:5]:
                lines.append(f"- {item}")
        lines.extend(["", "## Immediate simulation guidance"])
        lines.append("- Use the baseline state as a starting point, then let pressure, support, and progress shift tone turn by turn.")
        lines.append("- The conscious layer should only feel the filtered version of this state, not the raw numbers.")
        return "\n".join(lines) + "\n"

    def _memory(self, package: ReplicaPackage) -> str:
        groups: dict[str, list[MemoryItem]] = defaultdict(list)
        for memory in package.memory_graph:
            if self._is_meaningful_text(memory.summary):
                groups[memory.kind].append(memory)
        lines = ["# MEMORY", "", "## Summary"]
        kept = sum(len(items) for items in groups.values())
        lines.append(f"- Extracted {kept} high-signal memory items from {len(package.memory_graph)} raw memory candidates and {len(package.memory_edges)} memory edges.")
        lines.extend(["", "## Memory by kind"])
        for kind in ("episodic", "semantic_self", "social", "procedural"):
            items = groups.get(kind, [])
            lines.append(f"### {kind}")
            if not items:
                lines.append("- No memories extracted for this kind.")
                continue
            for memory in items[:8]:
                tags = f" [{', '.join(memory.tags[:4])}]" if memory.tags else ""
                lines.append(f"- {memory.summary}{tags}")
                lines.extend(self._memory_evidence_lines(memory, 2))
        lines.extend(["", "## Memory edge themes"])
        if package.memory_edges:
            for edge in package.memory_edges[:12]:
                lines.append(
                    f"- {edge.relation}: {edge.source_memory_id} -> {edge.target_memory_id} (weight {edge.weight:.2f})"
                )
        else:
            lines.append("- No memory edges were extracted.")
        return "\n".join(lines) + "\n"

    def _top_scored(self, scores: dict[str, TraitScore], limit: int) -> list[str]:
        return [self._title(name) for name, _ in self._top_score_pairs(scores, limit)]

    def _top_score_pairs(self, scores: dict[str, TraitScore], limit: int) -> list[tuple[str, TraitScore]]:
        return sorted(scores.items(), key=lambda item: (item[1].value, item[1].confidence), reverse=True)[:limit]

    def _score_evidence_lines(self, scores: dict[str, TraitScore], limit: int) -> list[str]:
        lines: list[str] = []
        used = 0
        for name, score in self._top_score_pairs(scores, len(scores)):
            for evidence in score.evidence:
                lines.append(f"- {self._title(name)}: {self._evidence_label(evidence)}")
                used += 1
                if used >= limit:
                    return lines
        return lines or ["- No direct evidence spans were preserved for this section."]

    def _collect_evidence(self, *scores: TraitScore) -> list[EvidenceSpan]:
        evidence: list[EvidenceSpan] = []
        for score in scores:
            evidence.extend(score.evidence)
        return evidence

    def _evidence_lines(self, evidence: list[EvidenceSpan], limit: int) -> list[str]:
        if not evidence:
            return ["- No direct evidence spans were preserved for this section."]
        return [f"- {self._evidence_label(item)}" for item in evidence[:limit]]

    def _memory_evidence_lines(self, memory: MemoryItem, limit: int) -> list[str]:
        if not memory.evidence:
            return []
        return [f"  - Evidence: {self._evidence_label(item)}" for item in memory.evidence[:limit]]

    def _message_lines(self, messages: list[NormalizedMessage]) -> list[str]:
        return [f"- `{Path(message.source.source_file).name}` :: {' '.join(message.content.split())[:260]}" for message in messages]

    def _evidence_label(self, evidence: EvidenceSpan) -> str:
        source = Path(evidence.source.source_file).name
        excerpt = " ".join(evidence.excerpt.split())
        return f"`{source}` :: {excerpt}"

    def _name_list(self, names: list[str]) -> str:
        if not names:
            return "mixed signals"
        if len(names) == 1:
            return names[0]
        return ", ".join(names[:-1]) + f", and {names[-1]}"

    def _title(self, value: str) -> str:
        return value.replace("_", " ")

    def _key_messages(self, messages: list[NormalizedMessage], limit: int) -> list[NormalizedMessage]:
        ranked = sorted(
            (message for message in messages if self._is_meaningful_text(message.content)),
            key=self._message_rank,
            reverse=True,
        )
        return ranked[:limit]

    def _message_rank(self, message: NormalizedMessage) -> tuple[float, int]:
        text = " ".join(message.content.lower().split())
        keywords = (
            "goal",
            "want",
            "need",
            "build",
            "ship",
            "mvp",
            "backend",
            "frontend",
            "workflow",
            "architecture",
            "revenue",
            "trust",
            "users",
            "demo",
            "yc",
            "startup",
            "context",
            "prompt",
            "deploy",
            "money",
        )
        score = sum(keyword in text for keyword in keywords)
        score += min(len(text.split()) / 20, 3)
        if "json" in text or "step" in text or "plan" in text:
            score += 1
        if self._conversation_peer(message):
            score += 1
        return (score, len(text))

    def _is_meaningful_text(self, text: str) -> bool:
        normalized = " ".join(text.split())
        lowered = normalized.lower()
        if len(normalized) < 18:
            return False
        if lowered.startswith(("started a call", "join", "misclic", "@everyone", "@10 > 7 can u hop on", "r u there", "can u come")):
            return False
        if lowered in {"join up", "join", "always", "^^", "gimme 1 sec", "lock in before then"}:
            return False
        if re.fullmatch(r"https?://\S+", lowered):
            return False
        if lowered.count("@") and len(normalized.split()) <= 4:
            return False
        alpha_words = re.findall(r"[a-zA-Z]{3,}", normalized)
        return len(alpha_words) >= 4

    def _relationship_views(self, package: ReplicaPackage, person_messages: list[NormalizedMessage]) -> dict[str, dict[str, float]]:
        views: dict[str, dict[str, float]] = {}
        for relation, metrics in package.relationship_adapters.adapters.items():
            views[relation] = {name: score.value for name, score in metrics.items()}
        for relation in self._inferred_relationships(person_messages):
            relation_metrics = views.setdefault(relation, {})
            relation_metrics.setdefault("interaction_intensity", 0.62)
            relation_metrics.setdefault("context_specificity", 0.58)
        return views

    def _inferred_relationships(self, person_messages: list[NormalizedMessage]) -> list[str]:
        found: list[str] = []
        for message in person_messages:
            peer = self._conversation_peer(message)
            if peer and peer not in found:
                found.append(peer)
        return found

    def _messages_for_relationship(self, person_messages: list[NormalizedMessage], relation: str) -> list[NormalizedMessage]:
        return [message for message in self._key_messages(person_messages, 30) if self._conversation_peer(message) == relation]

    def _conversation_peer(self, message: NormalizedMessage) -> str | None:
        if message.recipient:
            return str(message.recipient)
        stem = Path(message.source.source_file).stem.lower()
        if "-to-" not in stem:
            return None
        left, right = stem.split("-to-", 1)
        author = message.author.lower()
        if author == left:
            return self._humanize_name(right)
        if author == right:
            return self._humanize_name(left)
        if author in right:
            return self._humanize_name(left)
        if author in left:
            return self._humanize_name(right)
        return None

    def _humanize_name(self, value: str) -> str:
        cleaned = value.replace("_", " ").replace("-", " ").strip()
        mapping = {"navi": "Navilan"}
        return mapping.get(cleaned, cleaned.title())
