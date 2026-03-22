from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Protocol

from openai import OpenAI

from backend.config import AppConfig
from backend.schemas import ActionIntent, FeltStatePacket, HiddenReflection
from backend.utils import clamp, stable_score


GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_DEFAULT_MODEL = "gemini-3-flash-preview"


@dataclass
class ProviderContext:
    role: str
    model: str


class RuntimeProvider(Protocol):
    def conscious_action(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        strategy_name: str | None,
    ) -> ActionIntent: ...

    def hidden_reflection(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        latent_patterns: list[str],
        strategy_name: str | None,
    ) -> HiddenReflection: ...

    def judge_similarity(self, expected: str, actual: str, context: str) -> float: ...


class HeuristicProvider:
    def conscious_action(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        strategy_name: str | None,
    ) -> ActionIntent:
        text = prompt.strip()
        lowered = text.lower()
        if any(keyword in lowered for keyword in ["build", "implement", "task", "ship", "prototype"]):
            action_type = "simulate_work"
            target = "task_workspace"
        elif "?" in text or lowered.startswith(("why", "how", "what", "when", "who")):
            action_type = "respond"
            target = "conversation"
        else:
            action_type = "plan"
            target = "deliberation"
        if any("supported" in item.lower() for item in felt_state.felt_state):
            action_type = "ask_question"
            target = "collaboration"
        bias_text = ", ".join(felt_state.biases[:2]) or "steady judgment"
        strategy_suffix = f" using a {strategy_name} posture" if strategy_name else ""
        message = (
            f"I’m approaching this from my current state{strategy_suffix}. "
            f"{' '.join(felt_state.felt_state[:2])} "
            f"My next move is to {action_type.replace('_', ' ')} with {bias_text}."
        ).strip()
        return ActionIntent(
            action_type=action_type,
            reasoning_summary=f"Selected {action_type} based on task shape and felt-state biases.",
            target=target,
            message_or_plan=message,
            confidence=clamp(0.45 + stable_score(person_id, text, action_type) * 0.45),
        )

    def hidden_reflection(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        latent_patterns: list[str],
        strategy_name: str | None,
    ) -> HiddenReflection:
        lowered = prompt.lower()
        impulses = []
        adjustments = {}
        if any(word in lowered for word in ["deadline", "urgent", "today"]):
            impulses.append("Accelerate toward visible progress.")
            adjustments["urgency"] = 0.08
        if any(word in lowered for word in ["critic", "wrong", "failed", "bug"]):
            impulses.append("Protect status and narrow tolerance for criticism.")
            adjustments["defensiveness"] = 0.07
        if not impulses:
            impulses.append("Hold a balanced posture and keep integrating context.")
        return HiddenReflection(
            summary=f"Hidden appraisal tracks {', '.join(felt_state.priorities[:2])} while preserving latent patterns.",
            impulses=impulses,
            state_adjustments=adjustments,
            retrieved_drivers=latent_patterns[:3],
        )

    def judge_similarity(self, expected: str, actual: str, context: str) -> float:
        expected_words = set(expected.lower().split())
        actual_words = set(actual.lower().split())
        if not expected_words or not actual_words:
            return 0.0
        return clamp(len(expected_words & actual_words) / len(expected_words | actual_words))


class GeminiOpenAIProvider:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.api_key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
        self.base_url = (base_url or os.getenv("GEMINI_BASE_URL") or GEMINI_BASE_URL).strip()
        self.model = (model or os.getenv("GEMINI_MODEL") or GEMINI_DEFAULT_MODEL).strip()
        self.fallback = HeuristicProvider()
        self._client: OpenAI | None = None

    def conscious_action(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        strategy_name: str | None,
    ) -> ActionIntent:
        if not self._is_available():
            return self.fallback.conscious_action(person_id, prompt, felt_state, strategy_name)
        payload = self._json_completion(
            system_prompt=(
                "You are the conscious runtime of a dossier-derived replica agent. "
                "Return only valid JSON with keys: action_type, reasoning_summary, target, message_or_plan, confidence. "
                "Valid action_type values: respond, plan, ask_question, simulate_work. "
                "Do not mention hidden state numbers or hidden dossier internals."
            ),
            user_prompt=(
                f"Person: {person_id}\n"
                f"Prompt: {prompt}\n"
                f"Felt state: {' | '.join(felt_state.felt_state)}\n"
                f"Biases: {' | '.join(felt_state.biases)}\n"
                f"Priorities: {' | '.join(felt_state.priorities)}\n"
                f"Strategy: {strategy_name or 'default'}\n"
            ),
        )
        if payload is None:
            return self.fallback.conscious_action(person_id, prompt, felt_state, strategy_name)
        try:
            return ActionIntent.model_validate(payload)
        except Exception:
            return self.fallback.conscious_action(person_id, prompt, felt_state, strategy_name)

    def hidden_reflection(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        latent_patterns: list[str],
        strategy_name: str | None,
    ) -> HiddenReflection:
        if not self._is_available():
            return self.fallback.hidden_reflection(person_id, prompt, felt_state, latent_patterns, strategy_name)
        payload = self._json_completion(
            system_prompt=(
                "You are the hidden subconscious appraisal layer of a dossier-derived replica agent. "
                "Return only valid JSON with keys: summary, impulses, state_adjustments, retrieved_drivers. "
                "state_adjustments must be a JSON object whose numeric values stay between -0.15 and 0.15."
            ),
            user_prompt=(
                f"Person: {person_id}\n"
                f"Prompt: {prompt}\n"
                f"Felt state: {' | '.join(felt_state.felt_state)}\n"
                f"Biases: {' | '.join(felt_state.biases)}\n"
                f"Latent patterns: {' | '.join(latent_patterns[:8])}\n"
                f"Strategy: {strategy_name or 'default'}\n"
            ),
        )
        if payload is None:
            return self.fallback.hidden_reflection(person_id, prompt, felt_state, latent_patterns, strategy_name)
        try:
            return HiddenReflection.model_validate(payload)
        except Exception:
            return self.fallback.hidden_reflection(person_id, prompt, felt_state, latent_patterns, strategy_name)

    def judge_similarity(self, expected: str, actual: str, context: str) -> float:
        if not self._is_available():
            return self.fallback.judge_similarity(expected, actual, context)
        payload = self._json_completion(
            system_prompt=(
                "You are a behavioral similarity judge. Return only valid JSON with key score, "
                "where score is a number between 0 and 1."
            ),
            user_prompt=(
                f"Context:\n{context}\n\n"
                f"Expected:\n{expected}\n\n"
                f"Actual:\n{actual}\n"
            ),
        )
        if payload is None:
            return self.fallback.judge_similarity(expected, actual, context)
        try:
            return clamp(float(payload["score"]))
        except Exception:
            return self.fallback.judge_similarity(expected, actual, context)

    def _is_available(self) -> bool:
        return bool(self.api_key)

    def _client_instance(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        return self._client

    def _json_completion(self, *, system_prompt: str, user_prompt: str) -> dict[str, object] | None:
        try:
            response = self._client_instance().chat.completions.create(
                model=self.model,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            content = response.choices[0].message.content or ""
            return self._extract_json_payload(content)
        except Exception:
            return None

    def _extract_json_payload(self, text: str) -> dict[str, object]:
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("empty Gemini response")
        candidates = [cleaned]
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            candidates.append(cleaned[first_brace : last_brace + 1])
        for candidate in candidates:
            try:
                payload = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                return payload
        raise ValueError("Gemini response did not contain valid JSON")


class ClaudeCLIProvider:
    def __init__(self, command: str | None = None, extra_args: list[str] | None = None) -> None:
        self.command = command or shutil.which("claude") or "claude"
        self.extra_args = extra_args or []
        self.fallback = HeuristicProvider()

    def conscious_action(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        strategy_name: str | None,
    ) -> ActionIntent:
        system_prompt = (
            "Return JSON with keys: action_type, reasoning_summary, target, message_or_plan, confidence. "
            "Valid action_type values: respond, plan, ask_question, simulate_work. "
            "Act as the conscious layer only; do not mention hidden state numbers."
        )
        payload = (
            f"Person: {person_id}\n"
            f"Prompt: {prompt}\n"
            f"Felt state: {' | '.join(felt_state.felt_state)}\n"
            f"Biases: {' | '.join(felt_state.biases)}\n"
            f"Strategy: {strategy_name or 'default'}\n"
        )
        cmd = [
            self.command,
            "-p",
            "--output-format",
            "json",
            "--system-prompt",
            system_prompt,
            *self.extra_args,
            payload,
        ]
        try:
            completed = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=60)
            data = json.loads(completed.stdout)
            if "result" in data and isinstance(data["result"], str):
                data = json.loads(data["result"])
            return ActionIntent.model_validate(data)
        except Exception:
            return self.fallback.conscious_action(person_id, prompt, felt_state, strategy_name)

    def hidden_reflection(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        latent_patterns: list[str],
        strategy_name: str | None,
    ) -> HiddenReflection:
        system_prompt = (
            "Return JSON with keys: summary, impulses, state_adjustments, retrieved_drivers. "
            "Act as a hidden subconscious appraisal layer. Keep it compact."
        )
        payload = (
            f"Person: {person_id}\n"
            f"Prompt: {prompt}\n"
            f"Felt state: {' | '.join(felt_state.felt_state)}\n"
            f"Latent patterns: {' | '.join(latent_patterns[:6])}\n"
            f"Strategy: {strategy_name or 'default'}\n"
        )
        cmd = [
            self.command,
            "-p",
            "--output-format",
            "json",
            "--system-prompt",
            system_prompt,
            *self.extra_args,
            payload,
        ]
        try:
            completed = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=60)
            data = json.loads(completed.stdout)
            if "result" in data and isinstance(data["result"], str):
                data = json.loads(data["result"])
            return HiddenReflection.model_validate(data)
        except Exception:
            return self.fallback.hidden_reflection(person_id, prompt, felt_state, latent_patterns, strategy_name)

    def judge_similarity(self, expected: str, actual: str, context: str) -> float:
        system_prompt = (
            "Return JSON with key score between 0 and 1 for how behaviorally similar the actual reply is to the expected reply, given the context."
        )
        payload = f"Context:\n{context}\n\nExpected:\n{expected}\n\nActual:\n{actual}\n"
        cmd = [
            self.command,
            "-p",
            "--output-format",
            "json",
            "--system-prompt",
            system_prompt,
            *self.extra_args,
            payload,
        ]
        try:
            completed = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=60)
            data = json.loads(completed.stdout)
            if "result" in data and isinstance(data["result"], str):
                data = json.loads(data["result"])
            return clamp(float(data["score"]))
        except Exception:
            return self.fallback.judge_similarity(expected, actual, context)


class ContrastiveHeuristicProvider:
    def __init__(self) -> None:
        self.fallback = HeuristicProvider()

    def conscious_action(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        strategy_name: str | None,
    ) -> ActionIntent:
        return self.fallback.conscious_action(person_id, prompt, felt_state, strategy_name)

    def hidden_reflection(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        latent_patterns: list[str],
        strategy_name: str | None,
    ) -> HiddenReflection:
        return self.fallback.hidden_reflection(person_id, prompt, felt_state, latent_patterns, strategy_name)

    def judge_similarity(self, expected: str, actual: str, context: str) -> float:
        expected_words = expected.lower().split()
        actual_words = actual.lower().split()
        context_words = context.lower().split()
        if not expected_words or not actual_words:
            return 0.0
        precision = len(set(expected_words) & set(actual_words)) / max(1, len(set(actual_words)))
        context_anchor = len(set(context_words) & set(actual_words)) / max(1, len(set(context_words))) if context_words else 0.0
        length_penalty = abs(len(actual_words) - len(expected_words)) / max(1, len(expected_words))
        return clamp(precision * 0.65 + context_anchor * 0.25 - length_penalty * 0.15 + 0.1)


class EnsembleProvider:
    def __init__(self, primary: RuntimeProvider, secondary: RuntimeProvider, tertiary: RuntimeProvider | None = None) -> None:
        self.primary = primary
        self.secondary = secondary
        self.tertiary = tertiary

    def conscious_action(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        strategy_name: str | None,
    ) -> ActionIntent:
        return self.primary.conscious_action(person_id, prompt, felt_state, strategy_name)

    def hidden_reflection(
        self,
        person_id: str,
        prompt: str,
        felt_state: FeltStatePacket,
        latent_patterns: list[str],
        strategy_name: str | None,
    ) -> HiddenReflection:
        return self.primary.hidden_reflection(person_id, prompt, felt_state, latent_patterns, strategy_name)

    def judge_similarity(self, expected: str, actual: str, context: str) -> float:
        scores = [
            self.primary.judge_similarity(expected, actual, context),
            self.secondary.judge_similarity(expected, actual, context),
        ]
        if self.tertiary is not None:
            scores.append(self.tertiary.judge_similarity(expected, actual, context))
        average = sum(scores) / len(scores)
        disagreement_penalty = (max(scores) - min(scores)) * 0.08
        return clamp(average - disagreement_penalty)


class ProviderRouter:
    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config
        cli_command = None
        extra_args: list[str] = []
        if config is not None:
            cli_command = config.routing.conscious_runtime.command or config.routing.subconscious_runtime.command or config.routing.evaluator.command
            extra_args = (
                config.routing.conscious_runtime.extra_args
                or config.routing.subconscious_runtime.extra_args
                or config.routing.evaluator.extra_args
            )
        self._providers: dict[str, RuntimeProvider] = {
            "heuristic": HeuristicProvider(),
            "gemini_openai": GeminiOpenAIProvider(
                model=(
                    config.routing.conscious_runtime.model
                    if config is not None and config.routing.conscious_runtime.provider == "gemini_openai"
                    else None
                )
            ),
            "claude_cli": ClaudeCLIProvider(command=cli_command, extra_args=extra_args),
            "contrastive_heuristic": ContrastiveHeuristicProvider(),
        }
        self._providers["ensemble"] = EnsembleProvider(
            self._providers["gemini_openai"],
            self._providers["contrastive_heuristic"],
            self._providers["claude_cli"],
        )

    def get(self, provider_name: str) -> RuntimeProvider:
        return self._providers.get(provider_name, self._providers["heuristic"])

    def get_for_role(self, role: str) -> RuntimeProvider:
        if self.config is None:
            return self.get("heuristic")
        route = {
            "chunk_reader": self.config.routing.chunk_reader,
            "feature_refiner": self.config.routing.feature_refiner,
            "synthesizer": self.config.routing.synthesizer,
            "subconscious_runtime": self.config.routing.subconscious_runtime,
            "conscious_runtime": self.config.routing.conscious_runtime,
            "evaluator": self.config.routing.evaluator,
        }.get(role)
        if route is None:
            return self.get("heuristic")
        provider = self._providers.get(route.provider)
        if provider is None and route.provider == "claude_cli":
            provider = ClaudeCLIProvider(command=route.command, extra_args=route.extra_args)
            self._providers[route.provider] = provider
        if provider is None and route.provider == "gemini_openai":
            provider = GeminiOpenAIProvider(model=route.model)
            self._providers[route.provider] = provider
        return provider or self.get("heuristic")
