from __future__ import annotations

import json
import math
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from backend.schemas import EvidenceSpan, MemoryEdge, MemoryItem
from backend.utils import clamp


TOKEN_RE = re.compile(r"\b[a-z0-9_]{3,}\b")


def _connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def _managed_connection(path: Path):
    conn = _connect(path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


class MemoryStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with _managed_connection(self.db_path) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS memory_items (
                    memory_id TEXT PRIMARY KEY,
                    person_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    valence REAL NOT NULL,
                    salience REAL NOT NULL,
                    relationship TEXT,
                    tags_json TEXT NOT NULL,
                    participants_json TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS memory_edges (
                    edge_id TEXT PRIMARY KEY,
                    person_id TEXT NOT NULL,
                    source_memory_id TEXT NOT NULL,
                    target_memory_id TEXT NOT NULL,
                    relation TEXT NOT NULL,
                    weight REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_memory_person ON memory_items(person_id);
                CREATE INDEX IF NOT EXISTS idx_memory_edge_person ON memory_edges(person_id);
                """
            )

    def replace_person_memory(self, person_id: str, memories: list[MemoryItem], edges: list[MemoryEdge]) -> None:
        with _managed_connection(self.db_path) as conn:
            conn.execute("DELETE FROM memory_edges WHERE person_id = ?", (person_id,))
            conn.execute("DELETE FROM memory_items WHERE person_id = ?", (person_id,))
            conn.executemany(
                """
                INSERT INTO memory_items (
                    memory_id, person_id, kind, summary, valence, salience, relationship,
                    tags_json, participants_json, evidence_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        memory.memory_id,
                        memory.person_id,
                        memory.kind,
                        memory.summary,
                        memory.valence,
                        memory.salience,
                        memory.relationship,
                        json.dumps(memory.tags),
                        json.dumps(memory.participants),
                        json.dumps([item.model_dump(mode="json") for item in memory.evidence]),
                        memory.created_at.isoformat(),
                    )
                    for memory in memories
                ],
            )
            conn.executemany(
                """
                INSERT INTO memory_edges (
                    edge_id, person_id, source_memory_id, target_memory_id, relation, weight
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        edge.edge_id,
                        edge.person_id,
                        edge.source_memory_id,
                        edge.target_memory_id,
                        edge.relation,
                        edge.weight,
                    )
                    for edge in edges
                ],
            )

    def append_memories(self, person_id: str, memories: list[MemoryItem], edges: list[MemoryEdge]) -> None:
        if not memories and not edges:
            return
        with _managed_connection(self.db_path) as conn:
            for memory in memories:
                existing = conn.execute(
                    """
                    SELECT memory_id, salience, tags_json, participants_json, evidence_json
                    FROM memory_items
                    WHERE person_id = ? AND kind = ? AND summary = ?
                    """,
                    (person_id, memory.kind, memory.summary),
                ).fetchone()
                if existing:
                    merged_tags = sorted(set(json.loads(existing["tags_json"])) | set(memory.tags))
                    merged_participants = sorted(set(json.loads(existing["participants_json"])) | set(memory.participants))
                    merged_evidence = json.loads(existing["evidence_json"]) + [item.model_dump(mode="json") for item in memory.evidence]
                    conn.execute(
                        """
                        UPDATE memory_items
                        SET salience = ?, valence = ?, relationship = ?, tags_json = ?, participants_json = ?, evidence_json = ?
                        WHERE memory_id = ?
                        """,
                        (
                            clamp(max(float(existing["salience"]), memory.salience) + 0.04),
                            memory.valence,
                            memory.relationship,
                            json.dumps(merged_tags),
                            json.dumps(merged_participants),
                            json.dumps(merged_evidence[:8]),
                            existing["memory_id"],
                        ),
                    )
                else:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO memory_items (
                            memory_id, person_id, kind, summary, valence, salience, relationship,
                            tags_json, participants_json, evidence_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            memory.memory_id,
                            memory.person_id,
                            memory.kind,
                            memory.summary,
                            memory.valence,
                            memory.salience,
                            memory.relationship,
                            json.dumps(memory.tags),
                            json.dumps(memory.participants),
                            json.dumps([item.model_dump(mode="json") for item in memory.evidence]),
                            memory.created_at.isoformat(),
                        ),
                    )
            conn.executemany(
                """
                INSERT OR REPLACE INTO memory_edges (
                    edge_id, person_id, source_memory_id, target_memory_id, relation, weight
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        edge.edge_id,
                        edge.person_id,
                        edge.source_memory_id,
                        edge.target_memory_id,
                        edge.relation,
                        edge.weight,
                    )
                    for edge in edges
                ],
            )

    def query(self, person_id: str, prompt: str, relationship: str, top_k: int, hops: int) -> list[MemoryItem]:
        prompt_words = self._tokenize(prompt)
        if not prompt_words:
            prompt_words = [prompt.lower()]
        with _managed_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM memory_items WHERE person_id = ? ORDER BY salience DESC",
                (person_id,),
            ).fetchall()
            scored = []
            for row in rows:
                summary = row["summary"].lower()
                tags = json.loads(row["tags_json"])
                participants = json.loads(row["participants_json"])
                summary_words = self._tokenize(summary)
                lexical_overlap = len(set(prompt_words) & set(summary_words)) / max(1, len(set(prompt_words) | set(summary_words)))
                semantic_overlap = self._semantic_overlap(prompt_words, summary_words, tags, participants)
                relationship_bonus = 1 if relationship in tags or relationship in participants or relationship == (row["relationship"] or "") else 0
                recency = self._recency_weight(row["created_at"])
                kind_bonus = 0.06 if row["kind"] in {"episodic", "procedural"} else 0.03
                score = (
                    row["salience"] * 0.42
                    + lexical_overlap * 0.24
                    + semantic_overlap * 0.18
                    + relationship_bonus * 0.1
                    + recency * 0.06
                    + kind_bonus
                )
                scored.append((score, row["memory_id"]))
            scored.sort(key=lambda item: item[0], reverse=True)
            chosen_ids = [memory_id for _, memory_id in scored[:top_k]]
            frontier = set(chosen_ids)
            for _ in range(hops):
                if not frontier:
                    break
                edge_rows = conn.execute(
                    f"SELECT source_memory_id, target_memory_id FROM memory_edges WHERE person_id = ? AND (source_memory_id IN ({','.join('?' for _ in frontier)}) OR target_memory_id IN ({','.join('?' for _ in frontier)}))",
                    (person_id, *frontier, *frontier),
                ).fetchall()
                next_frontier: set[str] = set()
                for edge in edge_rows:
                    if edge["source_memory_id"] in frontier and edge["target_memory_id"] not in chosen_ids:
                        chosen_ids.append(edge["target_memory_id"])
                        next_frontier.add(edge["target_memory_id"])
                    if edge["target_memory_id"] in frontier and edge["source_memory_id"] not in chosen_ids:
                        chosen_ids.append(edge["source_memory_id"])
                        next_frontier.add(edge["source_memory_id"])
                frontier = next_frontier
            if not chosen_ids:
                return []
            selected = conn.execute(
                f"SELECT * FROM memory_items WHERE person_id = ? AND memory_id IN ({','.join('?' for _ in chosen_ids)})",
                (person_id, *chosen_ids),
            ).fetchall()
            by_id = {row["memory_id"]: self._row_to_memory(row) for row in selected}
            return [by_id[memory_id] for memory_id in chosen_ids if memory_id in by_id]

    def count_for_person(self, person_id: str) -> int:
        with _managed_connection(self.db_path) as conn:
            row = conn.execute("SELECT COUNT(*) AS count FROM memory_items WHERE person_id = ?", (person_id,)).fetchone()
            return int(row["count"]) if row else 0

    def edge_count_for_person(self, person_id: str) -> int:
        with _managed_connection(self.db_path) as conn:
            row = conn.execute("SELECT COUNT(*) AS count FROM memory_edges WHERE person_id = ?", (person_id,)).fetchone()
            return int(row["count"]) if row else 0

    def _row_to_memory(self, row: sqlite3.Row) -> MemoryItem:
        evidence_payload = json.loads(row["evidence_json"])
        evidence = [EvidenceSpan.model_validate(item) for item in evidence_payload]
        return MemoryItem.model_validate(
            {
                "memory_id": row["memory_id"],
                "person_id": row["person_id"],
                "kind": row["kind"],
                "summary": row["summary"],
                "valence": row["valence"],
                "salience": row["salience"],
                "relationship": row["relationship"],
                "tags": json.loads(row["tags_json"]),
                "participants": json.loads(row["participants_json"]),
                "evidence": evidence,
                "created_at": row["created_at"],
            }
        )

    def _tokenize(self, text: str) -> list[str]:
        return [token for token in TOKEN_RE.findall(text.lower()) if token not in {"this", "that", "with", "from", "have", "will"}]

    def _semantic_overlap(self, prompt_words: list[str], summary_words: list[str], tags: list[str], participants: list[str]) -> float:
        prompt_prefixes = {word[:4] for word in prompt_words if len(word) >= 4}
        summary_prefixes = {word[:4] for word in summary_words if len(word) >= 4}
        tag_tokens = {token for tag in tags for token in self._tokenize(str(tag))}
        participant_tokens = {token.lower() for token in participants}
        prefix_overlap = len(prompt_prefixes & summary_prefixes) / max(1, len(prompt_prefixes | summary_prefixes))
        tag_overlap = len(set(prompt_words) & (tag_tokens | participant_tokens)) / max(1, len(set(prompt_words)))
        return clamp(prefix_overlap * 0.7 + tag_overlap * 0.3)

    def _recency_weight(self, created_at: str) -> float:
        try:
            created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError:
            return 0.5
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        age_days = max(0.0, (datetime.now(timezone.utc) - created).total_seconds() / 86400)
        return clamp(math.exp(-age_days / 45.0))
