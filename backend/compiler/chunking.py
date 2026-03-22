from __future__ import annotations

from backend.config import ChunkingConfig
from backend.schemas import ChunkRecord, CoverageLedger, NormalizedMessage
from backend.utils import estimate_tokens


class Chunker:
    def __init__(self, config: ChunkingConfig) -> None:
        self.config = config

    def build_chunks(self, corpus_id: str, messages: list[NormalizedMessage], person_id: str | None = None) -> tuple[list[ChunkRecord], CoverageLedger]:
        chunks: list[ChunkRecord] = []
        current_ids: list[str] = []
        current_tokens = 0
        start_index = 0
        overlap: list[str] = []

        for index, message in enumerate(messages):
            message_tokens = estimate_tokens(message.content)
            should_flush = (
                current_ids
                and current_tokens + message_tokens > self.config.target_tokens
                and len(current_ids) >= self.config.min_chunk_messages
            )
            if should_flush:
                chunks.append(
                    ChunkRecord(
                        corpus_id=corpus_id,
                        person_id=person_id,
                        message_ids=list(current_ids),
                        start_index=start_index,
                        end_index=index - 1,
                        token_estimate=current_tokens,
                        overlap_from_previous=list(overlap),
                    )
                )
                overlap = current_ids[-self.config.overlap_messages :]
                current_ids = list(overlap)
                current_tokens = sum(estimate_tokens(messages[self._index_for_id(messages, mid)].content) for mid in current_ids)
                start_index = max(0, index - len(overlap))
            current_ids.append(message.message_id)
            current_tokens += message_tokens

        if current_ids:
            chunks.append(
                ChunkRecord(
                    corpus_id=corpus_id,
                    person_id=person_id,
                    message_ids=list(current_ids),
                    start_index=start_index,
                    end_index=len(messages) - 1,
                    token_estimate=current_tokens,
                    overlap_from_previous=list(overlap),
                )
            )

        covered = {mid for chunk in chunks for mid in chunk.message_ids}
        ledger = CoverageLedger(
            corpus_id=corpus_id,
            message_ids=[message.message_id for message in messages],
            chunk_ids=[chunk.chunk_id for chunk in chunks],
            uncovered_message_ids=[message.message_id for message in messages if message.message_id not in covered],
        )
        return chunks, ledger

    def _index_for_id(self, messages: list[NormalizedMessage], message_id: str) -> int:
        for index, message in enumerate(messages):
            if message.message_id == message_id:
                return index
        raise KeyError(message_id)

