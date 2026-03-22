from __future__ import annotations

from backend.schemas import FeltStatePacket, HiddenStateLedger


class FeltStateProjector:
    def project(self, state: HiddenStateLedger) -> FeltStatePacket:
        felt_state: list[str] = []
        biases: list[str] = []
        priorities: list[str] = []

        if state.energy < 0.4:
            felt_state.append("I feel low-energy and I can sense my patience shrinking.")
            biases.append("shorter planning horizon")
            priorities.append("preserve energy")
        if state.stress > 0.6:
            felt_state.append("I feel pressure building and I want uncertainty reduced fast.")
            biases.append("scope cutting")
            priorities.append("resolve blockers")
        if state.confidence < 0.45:
            felt_state.append("I do not feel fully sure of my footing right now.")
            biases.append("reassurance seeking")
        if state.confidence > 0.7:
            felt_state.append("I feel unusually capable and decisive.")
            biases.append("risk acceptance")
        if state.defensiveness > 0.5:
            felt_state.append("I can feel myself bracing against criticism.")
            biases.append("status protection")
        if state.motivation > 0.65:
            felt_state.append("I still want momentum and visible progress.")
            priorities.append("create visible progress")
        if state.empathy_available < 0.45:
            biases.append("reduced empathy")
        if state.perceived_support > 0.62:
            felt_state.append("I feel more supported, so asking for help feels safer.")
            priorities.append("use support wisely")
        if state.morale < 0.38:
            felt_state.append("My morale feels shaky and I am tempted to narrow the scope aggressively.")
            biases.append("protect momentum")

        if not felt_state:
            felt_state.append("I feel relatively steady and deliberate.")
        if not biases:
            biases.append("balanced judgment")
        if not priorities:
            priorities.append("make a coherent next move")
        return FeltStatePacket(felt_state=felt_state, biases=biases, priorities=priorities)
