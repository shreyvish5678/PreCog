from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.schemas import CorpusRecord, NormalizedMessage, SourcePointer
from backend.utils import slugify


MESSAGE_KEYS = ("content", "text", "message", "body")
AUTHOR_KEYS = ("author", "speaker", "user", "sender", "name")
TIMESTAMP_KEYS = ("timestamp", "created_at", "time", "date")


class CorpusIngestor:
    def ingest(self, corpus: CorpusRecord) -> list[NormalizedMessage]:
        root = Path(corpus.root_path)
        if not root.exists():
            raise FileNotFoundError(f"Corpus path does not exist: {root}")
        messages: list[NormalizedMessage] = []
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            messages.extend(self._read_file(path))
        return messages

    def _read_file(self, path: Path) -> list[NormalizedMessage]:
        suffix = path.suffix.lower()
        if suffix in {".json", ".jsonl"}:
            return self._read_json_like(path)
        return self._read_text_like(path)

    def _read_json_like(self, path: Path) -> list[NormalizedMessage]:
        raw = path.read_text(encoding="utf-8")
        signal_type = self._signal_type_for_path(path)
        if path.suffix.lower() == ".jsonl":
            items = [json.loads(line) for line in raw.splitlines() if line.strip()]
        else:
            loaded = json.loads(raw)
            if isinstance(loaded, dict):
                for key in ("messages", "data", "items"):
                    if key in loaded and isinstance(loaded[key], list):
                        loaded = loaded[key]
                        break
                else:
                    loaded = [loaded]
            items = loaded
        messages: list[NormalizedMessage] = []
        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                item = {"author": "unknown", "content": str(item)}
            content = self._json_content_for_signal(item, signal_type)
            if not str(content).strip():
                continue
            author = self._json_author_for_signal(item, path, signal_type)
            timestamp = self._parse_timestamp(self._first(item, TIMESTAMP_KEYS))
            conversation_id = item.get("conversation_id") or item.get("thread_id") or path.stem
            recipient = item.get("recipient")
            channel = item.get("channel")
            messages.append(
                NormalizedMessage(
                    author=str(author),
                    content=str(content),
                    timestamp=timestamp,
                    conversation_id=str(conversation_id) if conversation_id else None,
                    recipient=str(recipient) if recipient else None,
                    channel=str(channel) if channel else None,
                    source=SourcePointer(source_file=str(path), line_start=index, line_end=index, conversation_id=str(conversation_id)),
                    metadata={
                        **{k: v for k, v in item.items() if k not in MESSAGE_KEYS + AUTHOR_KEYS + TIMESTAMP_KEYS},
                        "signal_type": signal_type,
                        **self._work_artifact_metadata(item, signal_type),
                    },
                )
            )
        return messages

    def _read_text_like(self, path: Path) -> list[NormalizedMessage]:
        messages: list[NormalizedMessage] = []
        conversation_id = slugify(path.stem)
        signal_type = self._signal_type_for_path(path)
        lines = path.read_text(encoding="utf-8").splitlines()
        if signal_type == "work_artifact":
            return self._read_work_artifact(path, lines, conversation_id)
        if signal_type == "calendar":
            return self._read_calendar(path, lines, conversation_id)
        if signal_type == "interview":
            return self._read_interview(path, lines, conversation_id)
        if signal_type == "transcript":
            return self._read_transcript(path, lines, conversation_id)
        if signal_type == "email":
            return self._read_email(path, lines, conversation_id)
        if signal_type == "review_thread":
            return self._read_review_thread(path, lines, conversation_id)
        if signal_type in {"adjacent_text", "work_artifact", "calendar"}:
            blocks = self._paragraph_blocks(lines)
        else:
            blocks = [(index, index, line) for index, line in enumerate(lines, start=1)]
        for start_line, end_line, raw_block in blocks:
            line = raw_block.strip()
            if not line:
                continue
            if ":" in line[:64] and signal_type == "chat":
                maybe_author, content = line.split(":", 1)
                author = maybe_author.strip() or "unknown"
                body = content.strip() or raw_block.strip()
            else:
                author = path.stem if signal_type in {"work_artifact", "calendar"} else "unknown"
                body = raw_block.strip()
            messages.append(
                NormalizedMessage(
                    author=author,
                    content=body,
                    conversation_id=conversation_id,
                    source=SourcePointer(source_file=str(path), line_start=start_line, line_end=end_line, conversation_id=conversation_id),
                    metadata={"signal_type": signal_type, "source_kind": signal_type},
                )
            )
        return messages

    def _first(self, item: dict[str, Any], keys: Iterable[str]) -> Any:
        for key in keys:
            if key in item:
                return item[key]
        return None

    def _parse_timestamp(self, value: Any) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        raw = str(value)
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None

    def _signal_type_for_path(self, path: Path) -> str:
        lowered = str(path).lower()
        if any(part in lowered for part in ("/commits", "/prs", "/tickets", "/issues")):
            return "work_artifact"
        if any(part in lowered for part in ("/calendar", "/schedule")):
            return "calendar"
        if any(part in lowered for part in ("/interviews", "/questionnaire", "/survey")):
            return "interview"
        if any(part in lowered for part in ("/transcripts", "/meetings", "/calls")):
            return "transcript"
        if any(part in lowered for part in ("/emails", "/mail")):
            return "email"
        if any(part in lowered for part in ("/reviews", "/review_threads")):
            return "review_thread"
        if path.suffix.lower() in {".md", ".txt"}:
            return "adjacent_text"
        return "chat"

    def _json_content_for_signal(self, item: dict[str, Any], signal_type: str) -> str:
        if signal_type != "work_artifact":
            return str(self._first(item, MESSAGE_KEYS) or "")
        title = str(item.get("title") or item.get("summary") or item.get("subject") or "").strip()
        body = str(self._first(item, MESSAGE_KEYS) or item.get("description") or item.get("diff_summary") or "").strip()
        labels = item.get("labels") or item.get("tags") or []
        label_text = ", ".join(str(label) for label in labels if str(label).strip())
        parts = [part for part in [title, body, label_text] if part]
        return "\n".join(parts)

    def _json_author_for_signal(self, item: dict[str, Any], path: Path, signal_type: str) -> str:
        if signal_type == "work_artifact":
            return str(item.get("author") or item.get("assignee") or item.get("owner") or path.stem or "unknown")
        return str(self._first(item, AUTHOR_KEYS) or "unknown")

    def _work_artifact_metadata(self, item: dict[str, Any], signal_type: str) -> dict[str, Any]:
        if signal_type != "work_artifact":
            return {}
        title = str(item.get("title") or item.get("summary") or item.get("subject") or "").strip()
        lowered = f"{title}\n{self._first(item, MESSAGE_KEYS) or item.get('description') or ''}".lower()
        artifact_kind = "generic"
        if any(word in lowered for word in ("fix", "bug", "incident", "regression")):
            artifact_kind = "bugfix"
        elif any(word in lowered for word in ("feat", "feature", "implement", "add", "launch")):
            artifact_kind = "feature"
        elif any(word in lowered for word in ("refactor", "cleanup", "simplify", "rename")):
            artifact_kind = "refactor"
        source_kind = "artifact"
        if any(key in item for key in ("sha", "diff_summary", "files_changed")):
            source_kind = "commit"
        elif any(key in item for key in ("review_comments", "approvals", "requested_changes")):
            source_kind = "pull_request"
        return {
            "artifact_title": title[:120],
            "artifact_kind": artifact_kind,
            "source_kind": source_kind,
            "artifact_status": item.get("status") or item.get("state"),
            "artifact_labels": item.get("labels") or item.get("tags") or [],
        }

    def _paragraph_blocks(self, lines: list[str]) -> list[tuple[int, int, str]]:
        blocks: list[tuple[int, int, str]] = []
        current: list[str] = []
        start = 1
        for index, line in enumerate(lines, start=1):
            if line.strip():
                if not current:
                    start = index
                current.append(line.rstrip())
                continue
            if current:
                blocks.append((start, index - 1, "\n".join(current)))
                current = []
        if current:
            blocks.append((start, len(lines), "\n".join(current)))
        return blocks

    def _read_work_artifact(self, path: Path, lines: list[str], conversation_id: str) -> list[NormalizedMessage]:
        messages: list[NormalizedMessage] = []
        blocks = self._paragraph_blocks(lines)
        for start, end, block in blocks:
            title = block.splitlines()[0].strip("-# ").strip()
            lowered = block.lower()
            artifact_kind = "generic"
            if "fix" in lowered or "bug" in lowered:
                artifact_kind = "bugfix"
            elif "feat" in lowered or "feature" in lowered or "implement" in lowered:
                artifact_kind = "feature"
            elif "refactor" in lowered or "cleanup" in lowered:
                artifact_kind = "refactor"
            messages.append(
                NormalizedMessage(
                    author=path.stem,
                    content=block,
                    conversation_id=conversation_id,
                    source=SourcePointer(source_file=str(path), line_start=start, line_end=end, conversation_id=conversation_id),
                    metadata={
                        "signal_type": "work_artifact",
                        "artifact_title": title[:120],
                        "artifact_kind": artifact_kind,
                        "source_kind": "artifact",
                    },
                )
            )
        return messages

    def _read_calendar(self, path: Path, lines: list[str], conversation_id: str) -> list[NormalizedMessage]:
        messages: list[NormalizedMessage] = []
        for index, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            messages.append(
                NormalizedMessage(
                    author="calendar",
                    content=stripped,
                    conversation_id=conversation_id,
                    source=SourcePointer(source_file=str(path), line_start=index, line_end=index, conversation_id=conversation_id),
                    metadata={"signal_type": "calendar", "event_entry": True},
                )
            )
        return messages

    def _read_interview(self, path: Path, lines: list[str], conversation_id: str) -> list[NormalizedMessage]:
        messages: list[NormalizedMessage] = []
        current_speaker = "interviewer"
        current_lines: list[str] = []
        start_line = 1

        def flush(end_line: int) -> None:
            nonlocal current_lines, start_line, current_speaker
            if not current_lines:
                return
            messages.append(
                NormalizedMessage(
                    author=current_speaker,
                    content="\n".join(current_lines).strip(),
                    conversation_id=conversation_id,
                    source=SourcePointer(source_file=str(path), line_start=start_line, line_end=end_line, conversation_id=conversation_id),
                    metadata={"signal_type": "interview"},
                )
            )
            current_lines = []

        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line:
                flush(index - 1)
                continue
            if line.lower().startswith(("q:", "question:")):
                flush(index - 1)
                current_speaker = "interviewer"
                start_line = index
                current_lines = [line.split(":", 1)[1].strip()]
                continue
            if line.lower().startswith(("a:", "answer:", "respondent:")):
                flush(index - 1)
                current_speaker = path.stem
                start_line = index
                current_lines = [line.split(":", 1)[1].strip()]
                continue
            if not current_lines:
                start_line = index
            current_lines.append(line)
        flush(len(lines))
        return messages

    def _read_transcript(self, path: Path, lines: list[str], conversation_id: str) -> list[NormalizedMessage]:
        messages: list[NormalizedMessage] = []
        current_author = "unknown"
        current_lines: list[str] = []
        start_line = 1

        def flush(end_line: int) -> None:
            nonlocal current_lines, start_line, current_author
            if not current_lines:
                return
            messages.append(
                NormalizedMessage(
                    author=current_author,
                    content="\n".join(current_lines).strip(),
                    conversation_id=conversation_id,
                    source=SourcePointer(source_file=str(path), line_start=start_line, line_end=end_line, conversation_id=conversation_id),
                    metadata={"signal_type": "transcript", "source_kind": "transcript"},
                )
            )
            current_lines = []

        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line:
                flush(index - 1)
                continue
            speaker_line = line
            if line.startswith("[") and "]" in line:
                speaker_line = line.split("]", 1)[1].strip()
            if ":" in speaker_line[:80]:
                speaker, content = speaker_line.split(":", 1)
                flush(index - 1)
                current_author = speaker.strip() or "unknown"
                start_line = index
                current_lines = [content.strip()]
                continue
            if not current_lines:
                start_line = index
            current_lines.append(line)
        flush(len(lines))
        return messages

    def _read_email(self, path: Path, lines: list[str], conversation_id: str) -> list[NormalizedMessage]:
        headers: dict[str, str] = {}
        body_lines: list[str] = []
        in_headers = True
        header_start = 1
        for index, raw in enumerate(lines, start=1):
            line = raw.rstrip()
            if in_headers and ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().lower()] = value.strip()
                continue
            if in_headers and not line.strip():
                in_headers = False
                header_start = index + 1
                continue
            body_lines.append(line)
        body = "\n".join(line for line in body_lines if line.strip()).strip()
        if not body:
            return []
        author = headers.get("from", path.stem)
        recipient = headers.get("to")
        subject = headers.get("subject", "")
        timestamp = self._parse_timestamp(headers.get("date"))
        return [
            NormalizedMessage(
                author=author,
                content=f"{subject}\n{body}".strip(),
                timestamp=timestamp,
                conversation_id=conversation_id,
                recipient=recipient,
                source=SourcePointer(source_file=str(path), line_start=header_start, line_end=len(lines), conversation_id=conversation_id),
                metadata={"signal_type": "email", "source_kind": "email", "subject": subject},
            )
        ]

    def _read_review_thread(self, path: Path, lines: list[str], conversation_id: str) -> list[NormalizedMessage]:
        messages: list[NormalizedMessage] = []
        current_author = "reviewer"
        current_lines: list[str] = []
        start_line = 1

        def flush(end_line: int) -> None:
            nonlocal current_author, current_lines, start_line
            if not current_lines:
                return
            messages.append(
                NormalizedMessage(
                    author=current_author,
                    content="\n".join(current_lines).strip(),
                    conversation_id=conversation_id,
                    source=SourcePointer(source_file=str(path), line_start=start_line, line_end=end_line, conversation_id=conversation_id),
                    metadata={"signal_type": "review_thread", "source_kind": "review_thread"},
                )
            )
            current_lines = []

        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line:
                flush(index - 1)
                continue
            if ":" in line[:80]:
                author, content = line.split(":", 1)
                flush(index - 1)
                current_author = author.strip() or "reviewer"
                start_line = index
                current_lines = [content.strip()]
                continue
            if not current_lines:
                start_line = index
            current_lines.append(line)
        flush(len(lines))
        return messages
