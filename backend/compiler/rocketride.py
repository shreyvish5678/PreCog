from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path
from typing import Any

from backend.schemas import (
    CorpusRecord,
    NormalizedMessage,
    RocketRideConfig,
    RocketRideCorpusResult,
    RocketRidePersonContext,
)
from backend.utils import clamp, slugify

try:  # pragma: no cover - optional dependency path
    from rocketride import RocketRideClient
except Exception:  # pragma: no cover - optional dependency path
    RocketRideClient = None


class RocketRideCorpusAdapter:
    def enrich_corpus(
        self,
        corpus: CorpusRecord,
        messages: list[NormalizedMessage],
        config: RocketRideConfig | None,
        artifact_dir: Path,
    ) -> RocketRideCorpusResult | None:
        if not config or not config.enabled:
            return None

        result = RocketRideCorpusResult(
            enabled=True,
            pipeline_path=config.pipeline_path,
            task_token=config.task_token,
        )
        payload = self._build_payload(corpus, messages)
        payload_path = artifact_dir / "rocketride_payload.json"
        payload_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        result.payload_path = str(payload_path)

        if RocketRideClient is None:
            result.notes.append("RocketRide SDK is not installed. Run `pip install rocketride` to enable corpus enrichment.")
            return result

        uri = config.uri or os.getenv("ROCKETRIDE_URI")
        auth = config.apikey or os.getenv("ROCKETRIDE_APIKEY") or os.getenv("ROCKETRIDE_AUTH")
        if not uri:
            result.notes.append("Missing RocketRide URI. Set `ROCKETRIDE_URI` or pass `rocketride.uri`.")
            return result
        if not auth:
            result.notes.append("Missing RocketRide API key. Set `ROCKETRIDE_APIKEY`/`ROCKETRIDE_AUTH` or pass `rocketride.apikey`.")
            return result
        if not config.task_token and not config.pipeline_path:
            result.notes.append("RocketRide needs either an existing `task_token` or a `pipeline_path`.")
            return result
        if config.pipeline_path and not Path(config.pipeline_path).exists():
            result.notes.append(f"RocketRide pipeline does not exist: {config.pipeline_path}")
            return result

        try:
            raw_result = asyncio.run(
                self._execute(
                    payload=payload,
                    payload_path=payload_path,
                    config=config,
                    uri=uri,
                    auth=auth,
                )
            )
        except Exception as exc:
            result.notes.append(f"RocketRide invocation failed: {exc}")
            return result

        result.used = True
        result.task_token = str(raw_result.get("task_token") or result.task_token or "")
        result.raw_result = raw_result
        people, notes = self._parse_people(raw_result)
        result.people = people
        result.notes.extend(notes)
        if not people:
            result.notes.append("RocketRide completed, but no structured people context was found in the response.")
        return result

    def _build_payload(self, corpus: CorpusRecord, messages: list[NormalizedMessage]) -> dict[str, Any]:
        people = sorted({message.author for message in messages if message.author and message.author != "unknown"})
        return {
            "kind": "replica_chat_people_context_v1",
            "goal": "Read the chat corpus, identify the main people, summarize who they are, and suggest whether each person should be deployed as an agent.",
            "output_contract": {
                "people": [
                    {
                        "display_name": "string",
                        "person_id": "string",
                        "summary": "short paragraph grounded in the chat logs",
                        "strengths": ["list of strengths"],
                        "risks": ["list of risks or failure modes"],
                        "relationships": ["relationship/collaboration notes"],
                        "deployment_recommendation": "how this person should be deployed as an agent",
                        "confidence": 0.0,
                    }
                ]
            },
            "corpus": {
                "corpus_id": corpus.corpus_id,
                "name": corpus.name,
                "description": corpus.description,
                "target_person": corpus.target_person,
                "known_people": people,
                "message_count": len(messages),
            },
            "messages": [
                {
                    "message_id": message.message_id,
                    "author": message.author,
                    "content": message.content,
                    "conversation_id": message.conversation_id,
                    "recipient": message.recipient,
                    "channel": message.channel,
                    "timestamp": message.timestamp.isoformat() if message.timestamp else None,
                    "signal_type": str(message.metadata.get("signal_type", "chat")),
                    "source_file": message.source.source_file,
                }
                for message in messages
            ],
        }

    async def _execute(
        self,
        *,
        payload: dict[str, Any],
        payload_path: Path,
        config: RocketRideConfig,
        uri: str,
        auth: str,
    ) -> dict[str, Any]:
        assert RocketRideClient is not None
        prompt_text = self._build_prompt_text(payload)
        async with RocketRideClient(uri=uri, auth=auth) as client:
            token = config.task_token
            started_here = False
            if not token:
                use_kwargs: dict[str, Any] = {
                    "filepath": config.pipeline_path,
                    "use_existing": config.use_existing,
                }
                if config.threads is not None:
                    use_kwargs["threads"] = config.threads
                if config.args:
                    use_kwargs["args"] = config.args
                if config.ttl_seconds is not None:
                    use_kwargs["ttl"] = config.ttl_seconds
                use_result = await client.use(**use_kwargs)
                token = str(use_result.get("token") or "")
                if not token:
                    raise RuntimeError("RocketRide did not return a task token.")
                started_here = True

            try:
                result = await client.send(
                    token,
                    prompt_text,
                    objinfo={"name": payload_path.name, "filepath": str(payload_path)},
                    mimetype="text/plain",
                )
            finally:
                if started_here:
                    try:
                        await client.terminate(token)
                    except Exception:
                        pass

        return {
            "task_token": token,
            "result": result,
        }

    def _build_prompt_text(self, payload: dict[str, Any]) -> str:
        return (
            "You are extracting grounded people context from a chat corpus.\n"
            "Read the JSON payload below and return only valid JSON that matches the output_contract exactly.\n"
            "Do not wrap the answer in prose. If you use the chat evidence, keep the summaries specific and concrete.\n\n"
            f"{json.dumps(payload, indent=2)}"
        )

    def _parse_people(self, raw_result: dict[str, Any]) -> tuple[list[RocketRidePersonContext], list[str]]:
        notes: list[str] = []
        payload = raw_result.get("result", raw_result)
        container = self._find_people_container(payload)
        if container is None:
            container = self._extract_from_text(payload)
        if container is None:
            return [], notes

        raw_people = container.get("people") or container.get("persons") or container.get("person_contexts") or []
        people: list[RocketRidePersonContext] = []
        for item in raw_people:
            if not isinstance(item, dict):
                continue
            display_name = str(
                item.get("display_name")
                or item.get("name")
                or item.get("person")
                or item.get("person_name")
                or ""
            ).strip()
            summary = str(item.get("summary") or item.get("context") or item.get("identity") or "").strip()
            if not display_name or not summary:
                continue
            confidence = item.get("confidence", 0.55)
            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                confidence = 0.55
            people.append(
                RocketRidePersonContext(
                    person_id=str(item.get("person_id") or slugify(display_name)),
                    display_name=display_name,
                    summary=summary,
                    strengths=self._string_list(item.get("strengths") or item.get("traits") or item.get("capabilities")),
                    risks=self._string_list(item.get("risks") or item.get("watchouts") or item.get("failure_modes")),
                    relationships=self._string_list(
                        item.get("relationships") or item.get("relationship_notes") or item.get("collaboration")
                    ),
                    deployment_recommendation=str(
                        item.get("deployment_recommendation")
                        or item.get("agent_role")
                        or item.get("best_use_case")
                        or ""
                    ).strip(),
                    confidence=clamp(confidence),
                )
            )
        if not people:
            notes.append("RocketRide response was present, but it did not match the expected `people` JSON contract.")
        return people, notes

    def _find_people_container(self, value: Any) -> dict[str, Any] | None:
        if isinstance(value, dict):
            if any(key in value for key in ("people", "persons", "person_contexts")):
                return value
            for nested in value.values():
                found = self._find_people_container(nested)
                if found is not None:
                    return found
        elif isinstance(value, list):
            for item in value:
                found = self._find_people_container(item)
                if found is not None:
                    return found
        return None

    def _extract_from_text(self, value: Any) -> dict[str, Any] | None:
        candidates = self._string_candidates(value)
        for candidate in candidates:
            parsed = self._parse_jsonish_text(candidate)
            if not parsed:
                continue
            found = self._find_people_container(parsed)
            if found is not None:
                return found
        return None

    def _string_candidates(self, value: Any) -> list[str]:
        candidates: list[str] = []
        if isinstance(value, str):
            candidates.append(value)
        elif isinstance(value, list):
            for item in value:
                candidates.extend(self._string_candidates(item))
        elif isinstance(value, dict):
            for item in value.values():
                candidates.extend(self._string_candidates(item))
        return candidates

    def _parse_jsonish_text(self, text: str) -> dict[str, Any] | list[Any] | None:
        stripped = text.strip()
        if not stripped:
            return None
        for candidate in self._json_candidates(stripped):
            try:
                parsed = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, (dict, list)):
                return parsed
        return None

    def _json_candidates(self, text: str) -> list[str]:
        candidates = [text]
        fenced = re.findall(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
        candidates.extend(chunk.strip() for chunk in fenced if chunk.strip())
        first_object = text.find("{")
        last_object = text.rfind("}")
        if first_object != -1 and last_object > first_object:
            candidates.append(text[first_object : last_object + 1])
        first_array = text.find("[")
        last_array = text.rfind("]")
        if first_array != -1 and last_array > first_array:
            candidates.append(text[first_array : last_array + 1])
        return candidates

    def _string_list(self, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value.strip()] if value.strip() else []
        if isinstance(value, list):
            items: list[str] = []
            for item in value:
                if isinstance(item, str) and item.strip():
                    items.append(item.strip())
                elif isinstance(item, dict):
                    name = str(item.get("name") or item.get("summary") or "").strip()
                    if name:
                        items.append(name)
            return items
        return []
