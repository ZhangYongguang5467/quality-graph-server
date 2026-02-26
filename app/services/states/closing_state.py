"""Closing stage state implementation."""

from app.enums.project_stage import ProjectStage
from app.services.states.abstract_state import AbstractState


class ClosingState(AbstractState):
    """State handler for the CLOSING stage."""

    def check_event_sequence(self, current_stage: ProjectStage, event: str) -> None:
        raise NotImplementedError
