"""Project repository."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, ProjectMember
from app.models.repositories.abstract_repository import AbstractRepository


class ProjectRepository(AbstractRepository[Project]):
    """Data access layer for Project entities."""

    model = Project

    async def get_by_code(self, project_code: str) -> Project | None:
        stmt = select(Project).where(Project.project_code == project_code)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def count(self) -> int:
        stmt = select(func.count()).select_from(Project)
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def get_all_paginated(self, page: int, page_size: int) -> list[Project]:
        offset = (page - 1) * page_size
        stmt = select(Project).order_by(Project.created_at.desc()).offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class ProjectMemberRepository(AbstractRepository[ProjectMember]):
    """Data access layer for ProjectMember entities."""

    model = ProjectMember

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_by_project_id(self, project_id: str) -> list[ProjectMember]:
        stmt = select(ProjectMember).where(ProjectMember.project_id == project_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_member(
        self, project_id: str, user_name: str, role: str
    ) -> ProjectMember | None:
        stmt = select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_name == user_name,
            ProjectMember.role == role,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
