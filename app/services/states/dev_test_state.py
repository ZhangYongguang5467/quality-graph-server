"""Dev/test stage state implementation."""

from app.enums.project_stage import ProjectStage
from app.services.states.abstract_state import AbstractState


class DevTestState(AbstractState):
    """State handler for the DEV_TEST stage."""

    def check_event_sequence(self, current_stage: ProjectStage, event: str) -> None:
        raise NotImplementedError
