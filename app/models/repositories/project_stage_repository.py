"""ProjectStage repository."""

from app.models.project_stage import ProjectStageRecord
from app.models.repositories.abstract_repository import AbstractRepository


class ProjectStageRepository(AbstractRepository[ProjectStageRecord]):
    """Data access layer for ProjectStageRecord entities."""

    model = ProjectStageRecord
