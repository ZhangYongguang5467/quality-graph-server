"""Tests for ProjectService."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.exceptions.base_exceptions import ServiceException
from app.models.project import Project, ProjectMember
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.schemas.project_member import MemberCreate
from app.services.project_service import ProjectService


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.commit = AsyncMock()
    return session


@pytest.fixture
def service(mock_session: AsyncMock) -> ProjectService:
    return ProjectService(mock_session)


def _make_project(**overrides) -> MagicMock:
    defaults = {
        "id": "proj-1",
        "project_name": "Test Project",
        "project_code": "TP",
        "project_type": None,
        "description": None,
        "current_stage": "proposal",
        "status": "active",
        "milestone_plan": None,
        "dingtalk_webhook_url": None,
        "gitlab_project_id": None,
    }
    defaults.update(overrides)
    return MagicMock(spec=Project, **defaults)


def _make_member(**overrides) -> MagicMock:
    defaults = {
        "id": "mem-1",
        "project_id": "proj-1",
        "user_name": "alice",
        "role": "dev",
        "phone": None,
        "dingtalk_id": None,
    }
    defaults.update(overrides)
    return MagicMock(spec=ProjectMember, **defaults)
class TestCreateProject:
    @pytest.mark.asyncio
    async def test_create_success(self, service: ProjectService) -> None:
        data = ProjectCreate(project_name="P1", project_code="P1")
        service.project_repo.get_by_code = AsyncMock(return_value=None)
        service.project_repo.create = AsyncMock(return_value=_make_project())

        result = await service.create_project(data)

        assert result.project_code == "TP"
        service.session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_create_duplicate_code(self, service: ProjectService) -> None:
        data = ProjectCreate(project_name="P1", project_code="TP")
        service.project_repo.get_by_code = AsyncMock(return_value=_make_project())

        with pytest.raises(ServiceException) as exc_info:
            await service.create_project(data)
        assert exc_info.value.status_code == 409


class TestListProjects:
    @pytest.mark.asyncio
    async def test_list_paginated(self, service: ProjectService) -> None:
        service.project_repo.count = AsyncMock(return_value=2)
        service.project_repo.get_all_paginated = AsyncMock(
            return_value=[_make_project(), _make_project(id="proj-2")]
        )

        items, total = await service.list_projects(page=1, page_size=20)

        assert total == 2
        assert len(items) == 2


class TestGetProject:
    @pytest.mark.asyncio
    async def test_get_found(self, service: ProjectService) -> None:
        service.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        result = await service.get_project("proj-1")
        assert result.id == "proj-1"

    @pytest.mark.asyncio
    async def test_get_not_found(self, service: ProjectService) -> None:
        service.project_repo.get_by_id = AsyncMock(return_value=None)
        with pytest.raises(ServiceException) as exc_info:
            await service.get_project("missing")
        assert exc_info.value.status_code == 404
class TestUpdateProject:
    @pytest.mark.asyncio
    async def test_update_success(self, service: ProjectService) -> None:
        project = _make_project()
        service.project_repo.get_by_id = AsyncMock(return_value=project)
        service.project_repo.update = AsyncMock(return_value=project)

        data = ProjectUpdate(project_name="Updated")
        result = await service.update_project("proj-1", data)

        assert result is not None
        service.session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_no_changes(self, service: ProjectService) -> None:
        project = _make_project()
        service.project_repo.get_by_id = AsyncMock(return_value=project)

        data = ProjectUpdate()
        result = await service.update_project("proj-1", data)

        assert result is project
        service.session.commit.assert_not_awaited()


class TestDeleteProject:
    @pytest.mark.asyncio
    async def test_delete_success(self, service: ProjectService) -> None:
        project = _make_project()
        service.project_repo.get_by_id = AsyncMock(return_value=project)
        service.project_repo.delete = AsyncMock()

        await service.delete_project("proj-1")

        service.project_repo.delete.assert_awaited_once_with(project)
        service.session.commit.assert_awaited_once()


class TestAddMember:
    @pytest.mark.asyncio
    async def test_add_member_success(self, service: ProjectService) -> None:
        service.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        service.member_repo.get_member = AsyncMock(return_value=None)
        service.member_repo.create = AsyncMock(return_value=_make_member())

        data = MemberCreate(user_name="alice", role="dev")
        result = await service.add_member("proj-1", data)

        assert result.user_name == "alice"
        service.session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_add_member_duplicate(self, service: ProjectService) -> None:
        service.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        service.member_repo.get_member = AsyncMock(return_value=_make_member())

        data = MemberCreate(user_name="alice", role="dev")
        with pytest.raises(ServiceException) as exc_info:
            await service.add_member("proj-1", data)
        assert exc_info.value.status_code == 409
class TestRemoveMember:
    @pytest.mark.asyncio
    async def test_remove_success(self, service: ProjectService) -> None:
        member = _make_member()
        service.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        service.member_repo.get_by_id = AsyncMock(return_value=member)
        service.member_repo.delete = AsyncMock()

        await service.remove_member("proj-1", "mem-1")

        service.member_repo.delete.assert_awaited_once_with(member)

    @pytest.mark.asyncio
    async def test_remove_not_found(self, service: ProjectService) -> None:
        service.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        service.member_repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(ServiceException) as exc_info:
            await service.remove_member("proj-1", "missing")
        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_remove_wrong_project(self, service: ProjectService) -> None:
        member = _make_member(project_id="other-proj")
        service.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        service.member_repo.get_by_id = AsyncMock(return_value=member)

        with pytest.raises(ServiceException) as exc_info:
            await service.remove_member("proj-1", "mem-1")
        assert exc_info.value.status_code == 404


class TestListMembers:
    @pytest.mark.asyncio
    async def test_list_members(self, service: ProjectService) -> None:
        service.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        service.member_repo.get_by_project_id = AsyncMock(
            return_value=[_make_member(), _make_member(id="mem-2", user_name="bob")]
        )

        result = await service.list_members("proj-1")

        assert len(result) == 2
