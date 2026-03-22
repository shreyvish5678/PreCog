from __future__ import annotations

from collections.abc import Iterable
import re

from backend.schemas import MemoryEdge, MemoryItem
from backend.runtime.memory_store import MemoryStore

TOKEN_RE = re.compile(r"\b[a-z0-9_]{3,}\b")


class MemoryRetriever:
    def __init__(self, store: MemoryStore | None = None) -> None:
        self.store = store

    def retrieve(
        self,
        memories: Iterable[MemoryItem],
        edges: Iterable[MemoryEdge],
        prompt: str,
        relationship: str,
        top_k: int,
        hops: int = 1,
        person_id: str | None = None,
    ) -> list[MemoryItem]:
        if self.store is not None and person_id:
            persisted = self.store.query(person_id, prompt, relationship, top_k, hops)
            if persisted:
                return persisted
        memories = list(memories)
        edges = list(edges)
        prompt_words = set(TOKEN_RE.findall(prompt.lower()))
        scored = []
        for memory in memories:
            summary_words = set(TOKEN_RE.findall(memory.summary.lower()))
            overlap = len(prompt_words.intersection(summary_words)) / max(1, len(prompt_words | summary_words))
            semantic_overlap = len({word[:4] for word in prompt_words if len(word) >= 4}.intersection({word[:4] for word in summary_words if len(word) >= 4}))
            relationship_bonus = 1 if relationship in memory.tags or relationship in memory.participants or relationship == (memory.relationship or "") else 0
            recency_bonus = min(0.1, memory.created_at.timestamp() % 100 / 1000)
            score = memory.salience * 0.45 + overlap * 0.25 + semantic_overlap * 0.04 + relationship_bonus * 0.15 + recency_bonus
            scored.append((score, memory))
        scored.sort(key=lambda item: item[0], reverse=True)
        chosen = [memory for _, memory in scored[:top_k]]
        if hops <= 0:
            return chosen
        index = {memory.memory_id: memory for memory in memories}
        chosen_ids = {memory.memory_id for memory in chosen}
        frontier = set(chosen_ids)
        for _ in range(hops):
            next_frontier = set()
            for edge in edges:
                if edge.source_memory_id in frontier and edge.target_memory_id not in chosen_ids and edge.target_memory_id in index:
                    chosen.append(index[edge.target_memory_id])
                    chosen_ids.add(edge.target_memory_id)
                    next_frontier.add(edge.target_memory_id)
                elif edge.target_memory_id in frontier and edge.source_memory_id not in chosen_ids and edge.source_memory_id in index:
                    chosen.append(index[edge.source_memory_id])
                    chosen_ids.add(edge.source_memory_id)
                    next_frontier.add(edge.source_memory_id)
            frontier = next_frontier
            if not frontier:
                break
        return chosen[: max(top_k, len(chosen))]
