from __future__ import annotations

from collections import defaultdict

from backend.schemas import (
    AnalyzerFinding,
    EvidenceIndexEntry,
    EvidenceSpan,
    HeldOutExample,
    MemoryEdge,
    MemoryItem,
    NormalizedMessage,
    PersonCore,
    SynthesisReport,
)
from backend.utils import clamp


class ResearchSynthesizer:
    def build_evidence_index(self, person_id: str, findings: list[AnalyzerFinding]) -> list[EvidenceIndexEntry]:
        entries: list[EvidenceIndexEntry] = []
        for finding in findings:
            entries.append(
                EvidenceIndexEntry(
                    person_id=person_id,
                    facet=finding.role,
                    summary=finding.summary,
                    evidence=[e for score in finding.attributes.values() for e in score.evidence][:4],
                    confidence=clamp(self._average_confidence(finding)),
                )
            )
        return entries

    def build_held_out_examples(self, person_id: str, person_messages: list[NormalizedMessage]) -> list[HeldOutExample]:
        if len(person_messages) < 3:
            return []
        held_out = person_messages[-min(3, max(1, len(person_messages) // 4)) :]
        examples: list[HeldOutExample] = []
        for index, message in enumerate(held_out):
            context_messages = person_messages[max(0, len(person_messages) - len(held_out) - 2 + index) : len(person_messages) - len(held_out) + index]
            prompt_context = "\n".join(f"{item.author}: {item.content}" for item in context_messages) or "No prior context."
            examples.append(
                HeldOutExample(
                    person_id=person_id,
                    prompt_context=prompt_context,
                    expected_response=message.content,
                    relationship=str(message.metadata.get("relationship") or message.recipient or "peer"),
                    evidence=[
                        EvidenceSpan(
                            message_ids=[message.message_id],
                            excerpt=message.content[:240],
                            source=message.source,
                        )
                    ],
                )
            )
        return examples

    def build_synthesis_report(
        self,
        person_id: str,
        person_core: PersonCore,
        findings: list[AnalyzerFinding],
        person_messages: list[NormalizedMessage],
    ) -> SynthesisReport:
        role_buckets = defaultdict(list)
        for finding in findings:
            role_buckets[finding.role].append(finding)
        stable_patterns = []
        if person_core.values:
            stable_patterns.append(
                "Stable values appear to center on "
                + ", ".join(sorted(person_core.values.keys(), key=lambda key: person_core.values[key].value, reverse=True)[:3])
                + "."
            )
        if person_core.work_style:
            stable_patterns.append(
                "Repeated work-style tendencies include "
                + ", ".join(sorted(person_core.work_style.keys(), key=lambda key: person_core.work_style[key].value, reverse=True)[:3])
                + "."
            )
        dynamic_patterns = []
        if "dynamic_state_cues" in role_buckets:
            dynamic_patterns.append("State signals fluctuate across stress, confidence, motivation, and energy cues.")
        if any("?" in message.content for message in person_messages):
            dynamic_patterns.append("Question-asking suggests changing information needs and adaptive uncertainty handling.")
        research_notes = [
            f"Compiled from {len(person_messages)} direct messages and {len(findings)} specialist findings.",
            "Evidence is preserved per field so downstream evaluators can inspect claims rather than trust summaries blindly.",
        ]
        return SynthesisReport(
            person_id=person_id,
            summary=[
                f"{person_id} is modeled as a context-sensitive person with both stable identity structure and fast-changing state dynamics.",
                "The synthesis preserves contradictions rather than collapsing them into a single flattering story.",
            ],
            contradiction_map=person_core.contradictions,
            stable_patterns=stable_patterns,
            dynamic_patterns=dynamic_patterns,
            research_notes=research_notes,
        )

    def build_memory_edges(self, person_id: str, memories: list[MemoryItem]) -> list[MemoryEdge]:
        edges: list[MemoryEdge] = []
        for index, memory in enumerate(memories):
            for other in memories[index + 1 :]:
                relations = []
                if set(memory.tags) & set(other.tags):
                    relations.append(("same_theme", 0.6))
                if memory.relationship and memory.relationship == other.relationship:
                    relations.append(("same_relationship", 0.55))
                if set(memory.participants) & set(other.participants):
                    relations.append(("about_person", 0.45))
                if memory.kind == other.kind and memory.kind in {"episodic", "procedural"}:
                    relations.append(("supports", 0.4))
                for relation, weight in relations[:1]:
                    edges.append(
                        MemoryEdge(
                            person_id=person_id,
                            source_memory_id=memory.memory_id,
                            target_memory_id=other.memory_id,
                            relation=relation,
                            weight=weight,
                        )
                    )
        return edges

    def _average_confidence(self, finding: AnalyzerFinding) -> float:
        confidences = [score.confidence for score in finding.attributes.values()]
        if not confidences:
            return 0.45
        return sum(confidences) / len(confidences)
