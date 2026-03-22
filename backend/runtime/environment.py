from __future__ import annotations

from backend.config import SimulationConfig
from backend.schemas import ActionIntent
from backend.utils import clamp, stable_score


class SimulationEnvironment:
    def __init__(self, config: SimulationConfig) -> None:
        self.config = config

    def execute(self, action: ActionIntent, prompt: str, step: int, strategy_name: str | None = None) -> dict[str, float | str]:
        seed = stable_score(action.action_type, prompt, str(step), strategy_name or "default")
        blocker = seed < self.config.blocker_rate
        interrupted = self.config.blocker_rate <= seed < self.config.blocker_rate + self.config.interruption_rate
        hesitated = self.config.blocker_rate + self.config.interruption_rate <= seed < self.config.blocker_rate + self.config.interruption_rate + self.config.hesitation_rate
        switched = (
            self.config.blocker_rate + self.config.interruption_rate + self.config.hesitation_rate
            <= seed
            < self.config.blocker_rate + self.config.interruption_rate + self.config.hesitation_rate + self.config.task_switch_rate
        )
        asked_for_help = (
            self.config.blocker_rate + self.config.interruption_rate + self.config.hesitation_rate + self.config.task_switch_rate
            <= seed
            < self.config.blocker_rate + self.config.interruption_rate + self.config.hesitation_rate + self.config.task_switch_rate + self.config.help_seeking_rate
        )
        success = not blocker and seed > 0.18
        progress = self.config.progress_per_success if success else 0.04
        if action.action_type == "respond":
            progress *= 0.6
        if action.action_type == "plan":
            progress *= 0.8
        if hesitated:
            progress *= 0.55
        if switched:
            progress *= 0.5
        if asked_for_help:
            progress *= 0.65
        fatigue = self.config.fatigue_per_step + (0.04 if blocker else 0.0)
        note = "Progress made with human-like variance."
        if blocker:
            note = "A blocker disrupted forward motion."
        elif interrupted:
            note = "An interruption pulled attention away."
        elif hesitated:
            note = "Hesitation slowed the next move."
        elif switched:
            note = "Attention drift caused a temporary task switch."
        elif asked_for_help:
            note = "Help-seeking improved clarity but cost time."
        return {
            "success_signal": 0.3 if success else 0.05,
            "failure_signal": 0.25 if blocker else 0.0,
            "progress": clamp(progress),
            "effort_cost": clamp(fatigue),
            "blocker_pressure": 0.35 if blocker else 0.0,
            "interruption_cost": 0.2 if interrupted else 0.0,
            "hesitation_cost": 0.12 if hesitated else 0.0,
            "task_switch_cost": 0.14 if switched else 0.0,
            "help_seek_signal": 0.18 if asked_for_help else 0.0,
            "progress_relief": 0.15 if success else 0.02,
            "recovery": 0.05 if action.action_type == "plan" and not blocker else (0.04 if asked_for_help else 0.0),
            "status_risk": 0.12 if blocker else 0.03,
            "clarity_bonus": 0.14 if asked_for_help else (0.03 if action.action_type == "plan" else 0.0),
            "friction": 0.22 if hesitated else (0.2 if switched else (0.18 if blocker else 0.08)),
            "note": note,
        }
