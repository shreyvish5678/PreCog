from __future__ import annotations

import asyncio
import re
from collections import Counter, defaultdict

from backend.schemas import AnalyzerFinding, ChunkRecord, EvidenceSpan, MemoryItem, NormalizedMessage, SourcePointer, TraitScore
from backend.utils import clamp, stable_score


QUESTION_RE = re.compile(r"\?")
HEDGE_WORDS = {"maybe", "probably", "perhaps", "i think", "might"}
DIRECT_WORDS = {"must", "need", "should", "do it", "ship", "now"}
FEAR_WORDS = {"worried", "afraid", "risk", "failure", "stuck"}
VALUE_WORDS = {
    "speed": {"fast", "quick", "ship", "momentum"},
    "craft": {"quality", "clean", "correct", "craft"},
    "truth": {"honest", "true", "accuracy", "truth"},
    "autonomy": {"myself", "own", "independent", "autonomy"},
}
TECHNICAL_DOMAIN_WORDS = {
    "api_design": {"api", "endpoint", "request", "response", "interface"},
    "quality_focus": {"test", "quality", "correct", "regression", "coverage"},
    "debugging": {"bug", "fix", "issue", "debug", "incident"},
    "architecture": {"architecture", "system", "design", "refactor", "structure"},
}


class SpecialistAnalyzer:
    def _person_relevant_messages(self, messages: list[NormalizedMessage], person_id: str) -> list[NormalizedMessage]:
        relevant = []
        for message in messages:
            signal_type = str(message.metadata.get("signal_type", "chat"))
            if message.author == person_id:
                relevant.append(message)
                continue
            if signal_type in {"work_artifact", "calendar", "adjacent_text", "interview", "transcript", "email", "review_thread"} and person_id.lower() in message.content.lower():
                relevant.append(message)
        return relevant

    async def analyze_chunk(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> list[AnalyzerFinding]:
        tasks = [
            self._linguistic_style(chunk, messages, person_id),
            self._social_graph(chunk, messages, person_id),
            self._memory_extraction(chunk, messages, person_id),
            self._values_fears(chunk, messages, person_id),
            self._work_behavior(chunk, messages, person_id),
            self._dynamic_state_cues(chunk, messages, person_id),
            self._relationship_modeling(chunk, messages, person_id),
        ]
        return await asyncio.gather(*tasks)

    async def _linguistic_style(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> AnalyzerFinding:
        authored = self._person_relevant_messages(messages, person_id)
        token_counts = [len(message.content.split()) for message in authored] or [0]
        questions = sum(1 for message in authored if QUESTION_RE.search(message.content))
        hedges = sum(1 for message in authored if any(word in message.content.lower() for word in HEDGE_WORDS))
        direct = sum(1 for message in authored if any(word in message.content.lower() for word in DIRECT_WORDS))
        evidence = self._evidence_from_messages(authored[:2], "Representative style examples.")
        return AnalyzerFinding(
            role="linguistic_style",
            person_id=person_id,
            chunk_id=chunk.chunk_id,
            summary=f"Style cues for {person_id} in chunk {chunk.chunk_id}.",
            metrics={
                "avg_message_tokens": sum(token_counts) / max(1, len(token_counts)),
                "question_rate": questions / max(1, len(authored)),
                "hedging_rate": hedges / max(1, len(authored)),
                "directness_rate": direct / max(1, len(authored)),
            },
            attributes={
                "directness": TraitScore(
                    value=clamp(0.3 + direct / max(1, len(authored))),
                    confidence=0.65,
                    evidence=evidence,
                ),
                "curiosity": TraitScore(
                    value=clamp(0.2 + questions / max(1, len(authored))),
                    confidence=0.55,
                    evidence=evidence,
                ),
            },
        )

    async def _social_graph(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> AnalyzerFinding:
        relevant = self._person_relevant_messages(messages, person_id)
        replies_to = Counter(message.recipient or "group" for message in relevant)
        transcript_turns = sum(1 for message in relevant if str(message.metadata.get("signal_type", "")) == "transcript")
        metrics = {f"ties_{slug}": float(count) for slug, count in replies_to.items()}
        if transcript_turns:
            metrics["transcript_turns"] = float(transcript_turns)
        relationships = {peer: {"interaction_intensity": count / max(1, len(messages))} for peer, count in replies_to.items()}
        return AnalyzerFinding(
            role="social_graph",
            person_id=person_id,
            chunk_id=chunk.chunk_id,
            summary=f"Social interaction map for {person_id}.",
            metrics=metrics,
            relationships=relationships,
        )

    async def _memory_extraction(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> AnalyzerFinding:
        authored = self._person_relevant_messages(messages, person_id)
        memory_markers = ("remember", "before", "last time", "burned", "learned", "always")
        procedural_markers = ("usually", "i start", "i debug", "i ask for help", "i tend to")
        memories: list[MemoryItem] = []
        for message in authored:
            lowered = message.content.lower()
            signal_type = str(message.metadata.get("signal_type", "chat"))
            if any(marker in lowered for marker in memory_markers):
                memories.append(
                    MemoryItem(
                        person_id=person_id,
                        kind="episodic" if "last time" in lowered or "before" in lowered else "semantic_self",
                        summary=message.content,
                        valence=-0.1 if "burned" in lowered else 0.1,
                        salience=0.6,
                        tags=["memory", "autobiographical"],
                        participants=[person_id],
                        relationship=str(message.metadata.get("relationship") or message.recipient or "peer"),
                        evidence=self._evidence_from_messages([message], "Autobiographical memory cue."),
                    )
                )
            if any(marker in lowered for marker in procedural_markers):
                memories.append(
                    MemoryItem(
                        person_id=person_id,
                        kind="procedural",
                        summary=message.content,
                        salience=0.55,
                        tags=["procedure", "habit"],
                        participants=[person_id],
                        relationship=str(message.metadata.get("relationship") or message.recipient or "peer"),
                        evidence=self._evidence_from_messages([message], "Procedural or habit cue."),
                    )
                )
            if signal_type == "work_artifact":
                artifact_kind = str(message.metadata.get("artifact_kind") or "generic")
                memories.append(
                    MemoryItem(
                        person_id=person_id,
                        kind="procedural" if artifact_kind in {"feature", "refactor"} else "episodic",
                        summary=f"{artifact_kind} artifact: {message.content.splitlines()[0][:160]}",
                        salience=0.58,
                        tags=["artifact", artifact_kind, "engineering"],
                        participants=[person_id],
                        evidence=self._evidence_from_messages([message], "Engineering artifact cue."),
                    )
                )
            if signal_type == "transcript":
                memories.append(
                    MemoryItem(
                        person_id=person_id,
                        kind="social",
                        summary=f"Transcript exchange: {message.content[:180]}",
                        salience=0.48,
                        tags=["transcript", "conversation"],
                        participants=[person_id],
                        relationship=str(message.metadata.get("relationship") or "meeting"),
                        evidence=self._evidence_from_messages([message], "Meeting or transcript cue."),
                    )
                )
            if signal_type == "email":
                memories.append(
                    MemoryItem(
                        person_id=person_id,
                        kind="social",
                        summary=f"Email exchange: {message.content[:180]}",
                        salience=0.46,
                        tags=["email", "async_communication"],
                        participants=[person_id, *( [str(message.recipient)] if message.recipient else [] )],
                        relationship=str(message.metadata.get("relationship") or message.recipient or "async_contact"),
                        evidence=self._evidence_from_messages([message], "Email communication cue."),
                    )
                )
            if signal_type == "review_thread":
                memories.append(
                    MemoryItem(
                        person_id=person_id,
                        kind="social",
                        summary=f"Review thread: {message.content[:180]}",
                        salience=0.5,
                        tags=["review", "feedback"],
                        participants=[person_id],
                        relationship=str(message.metadata.get("relationship") or "reviewer"),
                        evidence=self._evidence_from_messages([message], "Review-thread cue."),
                    )
                )
            if message.recipient:
                memories.append(
                    MemoryItem(
                        person_id=person_id,
                        kind="social",
                        summary=f"{person_id} in relation to {message.recipient}: {message.content}",
                        salience=0.35,
                        tags=["relationship", str(message.recipient).lower()],
                        participants=[person_id, str(message.recipient)],
                        relationship=str(message.metadata.get("relationship") or message.recipient),
                        evidence=self._evidence_from_messages([message], "Relationship memory cue."),
                    )
                )
        return AnalyzerFinding(
            role="memory_extraction",
            person_id=person_id,
            chunk_id=chunk.chunk_id,
            summary=f"Recovered {len(memories)} candidate memories for {person_id}.",
            memories=memories,
        )

    async def _values_fears(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> AnalyzerFinding:
        authored = self._person_relevant_messages(messages, person_id)
        authored_text = " ".join(message.content.lower() for message in authored)
        attributes: dict[str, TraitScore] = {}
        for label, keywords in VALUE_WORDS.items():
            hit_count = sum(authored_text.count(keyword) for keyword in keywords)
            if hit_count:
                attributes[label] = TraitScore(
                    value=clamp(0.25 + hit_count * 0.15),
                    confidence=0.55,
                    evidence=self._evidence_from_messages(
                        authored[:2],
                        f"Signals of {label}.",
                    ),
                )
        fear_hits = sum(authored_text.count(word) for word in FEAR_WORDS)
        if fear_hits:
            attributes["fear_of_failure"] = TraitScore(
                value=clamp(0.2 + fear_hits * 0.15),
                confidence=0.5,
                evidence=self._evidence_from_messages(
                    authored[:2],
                    "Signals of worry, pressure, or fear.",
                ),
            )
        return AnalyzerFinding(
            role="values_fears",
            person_id=person_id,
            chunk_id=chunk.chunk_id,
            summary=f"Values and fears analysis for {person_id}.",
            attributes=attributes,
        )

    async def _work_behavior(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> AnalyzerFinding:
        authored = self._person_relevant_messages(messages, person_id)
        text = " ".join(message.content.lower() for message in authored)
        artifact_bonus = sum(1 for message in authored if message.metadata.get("artifact_kind") in {"feature", "refactor", "bugfix"})
        transcript_bonus = sum(1 for message in authored if str(message.metadata.get("signal_type", "")) == "transcript")
        words = {
            "visible_progress_bias": ("ship", "done", "working", "visible"),
            "scope_cutting_bias": ("mvp", "cut", "smaller", "scope"),
            "help_seeking_delay": ("stuck", "blocked", "help"),
            "overengineering_tendency": ("architecture", "perfect", "robust", "system"),
            "review_rigor": ("review", "feedback", "comment", "approve", "request changes"),
            "collaboration_drive": ("we", "together", "sync", "meeting", "align"),
            "async_communication": ("email", "subject", "follow up", "reply", "thread"),
        }
        attributes = {}
        for label, keys in words.items():
            score = sum(text.count(key) for key in keys)
            attributes[label] = TraitScore(
                value=clamp(0.2 + score * 0.12 + artifact_bonus * 0.03 + transcript_bonus * 0.02),
                confidence=0.52,
                evidence=self._evidence_from_messages(authored[:2], f"Work-style signals for {label}."),
            )
        for label, keys in TECHNICAL_DOMAIN_WORDS.items():
            score = sum(text.count(key) for key in keys)
            attributes[label] = TraitScore(
                value=clamp(0.18 + score * 0.1 + artifact_bonus * 0.04),
                confidence=0.5,
                evidence=self._evidence_from_messages(authored[:2], f"Engineering-signal evidence for {label}."),
            )
        return AnalyzerFinding(
            role="work_behavior",
            person_id=person_id,
            chunk_id=chunk.chunk_id,
            summary=f"Work-style analysis for {person_id}.",
            attributes=attributes,
        )

    async def _dynamic_state_cues(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> AnalyzerFinding:
        authored = self._person_relevant_messages(messages, person_id)
        authored_text = " ".join(message.content.lower() for message in authored)
        cues = {
            "stress": ("urgent", "stressed", "pressure", "deadline"),
            "energy": ("tired", "sleep", "rest", "exhausted"),
            "confidence": ("can do", "confident", "sure", "not sure"),
            "motivation": ("want", "excited", "motivated", "momentum"),
        }
        attributes = {}
        for label, keys in cues.items():
            score = sum(authored_text.count(key) for key in keys)
            attributes[label] = TraitScore(
                value=clamp(0.3 + score * 0.1),
                confidence=0.5,
                evidence=self._evidence_from_messages(
                    authored[:2],
                    f"Dynamic state cues for {label}.",
                ),
            )
        contradictions = []
        if "not sure" in authored_text and "can do" in authored_text:
            contradictions.append("Confidence fluctuates between doubt and strong self-assurance.")
        if "fast" in authored_text and "careful" in authored_text:
            contradictions.append("Tension between speed and carefulness appears repeatedly.")
        return AnalyzerFinding(
            role="dynamic_state_cues",
            person_id=person_id,
            chunk_id=chunk.chunk_id,
            summary=f"Dynamic-state cue analysis for {person_id}.",
            attributes=attributes,
            contradictions=contradictions,
        )

    async def _relationship_modeling(self, chunk: ChunkRecord, messages: list[NormalizedMessage], person_id: str) -> AnalyzerFinding:
        authored = self._person_relevant_messages(messages, person_id)
        buckets = defaultdict(list)
        for message in authored:
            relation = message.metadata.get("relationship") or message.recipient or "group"
            buckets[str(relation)].append(message)
        adapters = {}
        for relation, relation_messages in buckets.items():
            warmth_score = sum("thank" in message.content.lower() or "appreciate" in message.content.lower() for message in relation_messages)
            adapters[relation] = {
                "warmth_delta": clamp(0.1 + warmth_score / max(1, len(relation_messages))),
                "directness_delta": clamp(0.2 + stable_score(person_id, relation, chunk.chunk_id) * 0.4),
            }
        return AnalyzerFinding(
            role="relationship_modeling",
            person_id=person_id,
            chunk_id=chunk.chunk_id,
            summary=f"Relationship-specific adaptations for {person_id}.",
            relationships=adapters,
        )

    def _evidence_from_messages(self, messages: list[NormalizedMessage], note: str) -> list[EvidenceSpan]:
        evidence: list[EvidenceSpan] = []
        for message in messages:
            evidence.append(
                EvidenceSpan(
                    message_ids=[message.message_id],
                    excerpt=message.content[:240],
                    source=SourcePointer(
                        source_file=message.source.source_file,
                        line_start=message.source.line_start,
                        line_end=message.source.line_end,
                        conversation_id=message.conversation_id,
                    ),
                )
            )
        return evidence
