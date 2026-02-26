"""Stage service implementation."""

from app.enums.project_stage import ProjectStage
from app.services.stage_service_interface import IStageService


class StageService(IStageService):
    """Manages project stage transitions.

    Composes stage_state_manager + stage_strategy_manager + logics.
    """

    async def get_current_stage(self, project_id: str) -> ProjectStage:
        raise NotImplementedError

    async def transition_to(self, project_id: str, target_stage: ProjectStage) -> None:
        raise NotImplementedError
