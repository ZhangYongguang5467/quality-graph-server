from logging import getLogger

from app.enums.project_stage import ProjectStage
from app.exceptions.app_exceptions import StageTransitionError
from app.services.states.abstract_state import AbstractState

logger = getLogger(__name__)

# Valid stage transitions
VALID_TRANSITIONS: dict[ProjectStage, list[ProjectStage]] = {
    ProjectStage.PROPOSAL: [ProjectStage.DESIGN],
    ProjectStage.DESIGN: [ProjectStage.DEV_TEST],
    ProjectStage.DEV_TEST: [ProjectStage.RELEASE],
    ProjectStage.RELEASE: [ProjectStage.MONITORING],
    ProjectStage.MONITORING: [ProjectStage.CLOSING],
    ProjectStage.CLOSING: [],
}


class StageStateManager:
    """Manages project stage state transitions (State Pattern)."""

    def __init__(self) -> None:
        self.current_stage: ProjectStage = ProjectStage.PROPOSAL

    def set_state(self, stage: ProjectStage) -> None:
        self.current_stage = stage

    def check_transition(self, target_stage: ProjectStage) -> None:
        """Validate that the transition is allowed."""
        allowed = VALID_TRANSITIONS.get(self.current_stage, [])
        if target_stage not in allowed:
            raise StageTransitionError(
                f"Invalid transition from {self.current_stage.value} to {target_stage.value}",
                error_code="400101",
                status_code=400,
            )
        logger.debug(f"Transition allowed: {self.current_stage.value} -> {target_stage.value}")
