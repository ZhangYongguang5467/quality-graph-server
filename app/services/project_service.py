"""Project service: CRUD operations and member management."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.base_exceptions import ServiceException
from app.exceptions.error_codes import ErrorCode, ErrorMessage
from app.models.project import Project, ProjectMember
from app.models.repositories.project_repository import (
    ProjectMemberRepository,
    ProjectRepository,
)
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.schemas.project_member import MemberCreate

logger = logging.getLogger(__name__)


class ProjectService:
    """Business logic for project and member management."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.project_repo = ProjectRepository(session)
        self.member_repo = ProjectMemberRepository(session)

    async def create_project(self, data: ProjectCreate) -> Project:
        existing = await self.project_repo.get_by_code(data.project_code)
        if existing:
            raise ServiceException(
                f"Project with code '{data.project_code}' already exists",
                error_code=ErrorCode.DUPLICATE_KEY,
                user_message=ErrorMessage.get_message(ErrorCode.DUPLICATE_KEY),
                status_code=409,
            )
        project = Project(**data.model_dump())
        project = await self.project_repo.create(project)
        await self.session.commit()
        return project
    async def list_projects(self, page: int, page_size: int) -> tuple[list[Project], int]:
        total = await self.project_repo.count()
        items = await self.project_repo.get_all_paginated(page, page_size)
        return items, total

    async def get_project(self, project_id: str) -> Project:
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ServiceException(
                f"Project not found: {project_id}",
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                user_message=ErrorMessage.get_message(ErrorCode.RESOURCE_NOT_FOUND),
                status_code=404,
            )
        return project

    async def update_project(self, project_id: str, data: ProjectUpdate) -> Project:
        project = await self.get_project(project_id)
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return project
        project = await self.project_repo.update(project, update_data)
        await self.session.commit()
        return project

    async def delete_project(self, project_id: str) -> None:
        project = await self.get_project(project_id)
        await self.project_repo.delete(project)
        await self.session.commit()
    async def add_member(self, project_id: str, data: MemberCreate) -> ProjectMember:
        await self.get_project(project_id)
        existing = await self.member_repo.get_member(project_id, data.user_name, data.role)
        if existing:
            raise ServiceException(
                f"Member '{data.user_name}' with role '{data.role}' already exists",
                error_code=ErrorCode.DUPLICATE_KEY,
                user_message=ErrorMessage.get_message(ErrorCode.DUPLICATE_KEY),
                status_code=409,
            )
        member = ProjectMember(project_id=project_id, **data.model_dump())
        member = await self.member_repo.create(member)
        await self.session.commit()
        return member

    async def remove_member(self, project_id: str, member_id: str) -> None:
        await self.get_project(project_id)
        member = await self.member_repo.get_by_id(member_id)
        if not member or member.project_id != project_id:
            raise ServiceException(
                f"Member not found: {member_id}",
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                user_message=ErrorMessage.get_message(ErrorCode.RESOURCE_NOT_FOUND),
                status_code=404,
            )
        await self.member_repo.delete(member)
        await self.session.commit()

    async def list_members(self, project_id: str) -> list[ProjectMember]:
        await self.get_project(project_id)
        return await self.member_repo.get_by_project_id(project_id)
