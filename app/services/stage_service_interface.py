from abc import ABC, abstractmethod

from app.enums.project_stage import ProjectStage


class IStageService(ABC):
    """Interface for stage service implementations."""

    @abstractmethod
    async def get_current_stage(self, project_id: str) -> ProjectStage:
        """Get the current stage of a project."""
        ...

    @abstractmethod
    async def transition_to(self, project_id: str, target_stage: ProjectStage) -> None:
        """Transition a project to a new stage."""
        ...
