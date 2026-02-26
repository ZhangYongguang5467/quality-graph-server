"""Project repository."""

from app.models.project import Project
from app.models.repositories.abstract_repository import AbstractRepository


class ProjectRepository(AbstractRepository[Project]):
    """Data access layer for Project entities."""

    model = Project
