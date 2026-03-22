from __future__ import annotations

from backend.schemas import HiddenStateLedger, ReplicaPackage
from backend.utils import clamp


class SubconsciousAgent:
    def appraise(
        self,
        package: ReplicaPackage,
        current_state: HiddenStateLedger,
        prompt: str,
        relationship: str,
        recent_events: list[dict[str, float]],
        strategy_overlay: dict[str, float] | None = None,
    ) -> dict[str, float]:
        strategy_overlay = strategy_overlay or {}
        lowered = prompt.lower()
        triggers = package.subconscious_dossier.triggers
        driver_weights = package.subconscious_dossier.hidden_drivers
        blocker_pressure = 0.35 if any(word in lowered for word in ["blocked", "stuck", "risk", "deadline"]) else 0.12
        deadline_pressure = 0.4 if any(word in lowered for word in ["urgent", "asap", "today", "deadline"]) else 0.1
        threat = 0.3 if relationship in {"manager", "customer", "critic"} else 0.12
        ambiguity = 0.32 if any(word in lowered for word in ["unclear", "unknown", "figure out", "research"]) else 0.15
        success_signal = 0.18 if any(word in lowered for word in ["done", "shipped", "worked", "success"]) else 0.0
        failure_signal = 0.22 if any(word in lowered for word in ["failed", "wrong", "bug", "issue"]) else 0.0
        visible_progress_reward = strategy_overlay.get("visible_progress_reward", 0.15)
        scope_cut_bias = strategy_overlay.get("scope_cut_bias", 0.0)
        ambiguity_pressure = triggers.get("ambiguity_pressure").value if "ambiguity_pressure" in triggers else 0.4
        blocked_progress = triggers.get("blocked_progress").value if "blocked_progress" in triggers else 0.5
        speed_value = driver_weights.get("speed").value if "speed" in driver_weights else 0.5
        fear_failure = driver_weights.get("fear_of_failure").value if "fear_of_failure" in driver_weights else 0.3
        recent_failure = sum(event.get("failure_signal", 0.0) for event in recent_events[-3:])
        return {
            "blocker_pressure": clamp(blocker_pressure + scope_cut_bias * 0.1 + blocked_progress * 0.1),
            "deadline_pressure": clamp(deadline_pressure),
            "uncertainty": clamp(ambiguity + ambiguity_pressure * 0.15),
            "threat": clamp(threat + fear_failure * 0.12 + recent_failure * 0.08),
            "status_risk": clamp(threat * 0.8),
            "criticism": 0.2 if relationship in {"manager", "critic"} else 0.05,
            "effort_cost": 0.2 + current_state.urgency * 0.1 + current_state.burnout * 0.05,
            "progress_relief": success_signal + visible_progress_reward + speed_value * 0.05,
            "success_signal": success_signal,
            "failure_signal": failure_signal,
            "recovery": 0.05 if "rest" in lowered else 0.0,
            "clarity_bonus": 0.18 if "clear" in lowered or "plan" in lowered else 0.05,
            "interruption_cost": 0.12 if "interrupt" in lowered else 0.04,
            "meaning_alignment": 0.16 if any(word in lowered for word in ["important", "research", "build"]) else 0.08,
            "friction": clamp(ambiguity + threat * 0.25),
            "chronic_overload": 0.12 + max(0.0, current_state.stress - 0.5) * 0.2,
        }
