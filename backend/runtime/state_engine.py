from __future__ import annotations

from copy import deepcopy

from backend.schemas import HiddenStateLedger, StateModel
from backend.utils import clamp


class StateEngine:
    def initialize(self, person_id: str, state_model: StateModel) -> HiddenStateLedger:
        baselines = {name: score.value for name, score in state_model.baselines.items()}
        return HiddenStateLedger(
            person_id=person_id,
            energy=baselines.get("energy", 0.6),
            stress=baselines.get("stress", 0.3),
            focus=baselines.get("focus", 0.6),
            confidence=baselines.get("confidence", 0.6),
            motivation=baselines.get("motivation", 0.6),
            empathy_available=baselines.get("empathy_available", 0.6),
            burnout=baselines.get("burnout", 0.2),
            morale=0.6,
            defensiveness=0.2,
            urgency=0.4,
            perceived_support=0.5,
        )

    def update(self, state: HiddenStateLedger, params: StateModel, event: dict[str, float], note: str) -> HiddenStateLedger:
        dynamics = {name: score.value for name, score in params.dynamics.items()}
        next_state = deepcopy(state)
        next_state.stress = clamp(
            state.stress
            + event.get("blocker_pressure", 0.0) * dynamics.get("stress_reactivity", 0.6)
            + event.get("uncertainty", 0.0) * 0.2
            - event.get("progress_relief", 0.0) * dynamics.get("stress_recovery", 0.4)
        )
        next_state.energy = clamp(
            state.energy
            - event.get("effort_cost", 0.0) * dynamics.get("energy_depletion", 0.5)
            + event.get("recovery", 0.0) * dynamics.get("energy_recovery", 0.3)
        )
        next_state.focus = clamp(
            state.focus
            + event.get("clarity_bonus", 0.0) * 0.25
            - event.get("interruption_cost", 0.0) * 0.4
            - event.get("hesitation_cost", 0.0) * 0.2
            - event.get("task_switch_cost", 0.0) * 0.28
            - next_state.stress * 0.1
        )
        next_state.confidence = clamp(
            state.confidence
            + event.get("success_signal", 0.0) * dynamics.get("confidence_gain", 0.4)
            + event.get("help_seek_signal", 0.0) * 0.08
            - event.get("failure_signal", 0.0) * dynamics.get("confidence_drop", 0.45)
        )
        next_state.motivation = clamp(
            state.motivation
            + event.get("meaning_alignment", 0.0) * 0.2
            - event.get("friction", 0.0) * 0.2
            - event.get("task_switch_cost", 0.0) * 0.1
            - next_state.burnout * 0.1
        )
        next_state.empathy_available = clamp(
            state.empathy_available
            - next_state.stress * 0.08
            - event.get("threat", 0.0) * 0.12
            + state.perceived_support * 0.05
        )
        next_state.burnout = clamp(
            state.burnout
            + event.get("chronic_overload", 0.0) * dynamics.get("burnout_accumulation", 0.35)
            - event.get("recovery", 0.0) * dynamics.get("burnout_recovery", 0.2)
        )
        next_state.morale = clamp(
            state.morale
            + event.get("success_signal", 0.0) * 0.15
            - event.get("failure_signal", 0.0) * 0.1
            - next_state.burnout * 0.08
        )
        next_state.defensiveness = clamp(
            state.defensiveness
            + event.get("criticism", 0.0) * 0.35
            + event.get("status_risk", 0.0) * 0.2
            - state.perceived_support * 0.08
        )
        next_state.urgency = clamp(
            state.urgency
            + event.get("deadline_pressure", 0.0) * 0.35
            - event.get("progress_relief", 0.0) * 0.1
            + event.get("hesitation_cost", 0.0) * 0.08
        )
        next_state.perceived_support = clamp(
            state.perceived_support
            + event.get("help_seek_signal", 0.0) * 0.2
            + event.get("support_signal", 0.0) * 0.18
            - event.get("status_risk", 0.0) * 0.05
        )
        next_state.history = list(state.history) + [{"note": note, "event": event}]
        return next_state
