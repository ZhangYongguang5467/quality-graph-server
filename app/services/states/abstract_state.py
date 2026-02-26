from abc import ABC, abstractmethod

from app.enums.project_stage import ProjectStage


class AbstractState(ABC):
    """Abstract base class for project stage state implementations (State Pattern)."""

    @abstractmethod
    def check_event_sequence(self, current_stage: ProjectStage, event: str) -> None:
        """Check if the event is allowed in the current stage.

        Args:
            current_stage: The current project stage.
            event: Name of the event/operation to check.

        Raises:
            StageTransitionError: If the event is not allowed.
        """
        ...
