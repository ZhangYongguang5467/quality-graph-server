"""Tests for project API endpoints."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.dependencies.auth import get_current_user, require_admin, require_project_access
from app.main import app
from app.models.project import Project, ProjectMember
from app.models.user import User


def _admin_user() -> User:
    return User(
        id="admin-1", username="admin", email="admin@test.com",
        auth_provider="ldap", is_admin=True, is_active=True,
    )


def _normal_user() -> User:
    return User(
        id="user-1", username="member1", email="member1@test.com",
        auth_provider="ldap", is_admin=False, is_active=True,
    )


_NOW = datetime(2025, 1, 1, tzinfo=UTC)


def _make_project(**overrides) -> MagicMock:
    defaults = dict(
        id="proj-1", project_name="Test", project_code="TP",
        project_type=None, description=None, current_stage="proposal",
        status="active", milestone_plan=None, dingtalk_webhook_url=None,
        gitlab_project_id=None, sonarqube_project_key=None,
        zentao_project_id=None, confluence_space_key=None,
        created_at=_NOW, updated_at=_NOW,
    )
    defaults.update(overrides)
    return MagicMock(spec=Project, **defaults)


def _make_member(**overrides) -> MagicMock:
    defaults = dict(
        id="mem-1", project_id="proj-1", user_name="alice",
        role="dev", phone=None, dingtalk_id=None,
        created_at=_NOW, updated_at=_NOW,
    )
    defaults.update(overrides)
    return MagicMock(spec=ProjectMember, **defaults)
@pytest_asyncio.fixture
async def admin_client():
    app.dependency_overrides[require_admin] = lambda: _admin_user()
    app.dependency_overrides[get_current_user] = lambda: _admin_user()
    app.dependency_overrides[require_project_access] = lambda: _admin_user()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def member_client():
    app.dependency_overrides[get_current_user] = lambda: _normal_user()
    app.dependency_overrides[require_project_access] = lambda: _normal_user()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


class TestCreateProject:
    @pytest.mark.asyncio
    async def test_create_success(self, admin_client: AsyncClient) -> None:
        project = _make_project()
        with patch(
            "app.services.project_service.ProjectService.create_project",
            new_callable=AsyncMock, return_value=project,
        ):
            resp = await admin_client.post(
                "/api/v1/projects",
                json={"project_name": "Test", "project_code": "TP"},
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["data"]["project_code"] == "TP"

    @pytest.mark.asyncio
    async def test_create_missing_fields(self, admin_client: AsyncClient) -> None:
        resp = await admin_client.post("/api/v1/projects", json={})
        assert resp.status_code == 422
class TestListProjects:
    @pytest.mark.asyncio
    async def test_list_success(self, member_client: AsyncClient) -> None:
        projects = [_make_project(), _make_project(id="proj-2", project_code="TP2")]
        with patch(
            "app.services.project_service.ProjectService.list_projects",
            new_callable=AsyncMock, return_value=(projects, 2),
        ):
            resp = await member_client.get("/api/v1/projects?page=1&page_size=10")
        assert resp.status_code == 200
        body = resp.json()["data"]
        assert body["total"] == 2
        assert len(body["items"]) == 2


class TestGetProject:
    @pytest.mark.asyncio
    async def test_get_success(self, member_client: AsyncClient) -> None:
        with patch(
            "app.services.project_service.ProjectService.get_project",
            new_callable=AsyncMock, return_value=_make_project(),
        ):
            resp = await member_client.get("/api/v1/projects/proj-1")
        assert resp.status_code == 200
        assert resp.json()["data"]["id"] == "proj-1"


class TestUpdateProject:
    @pytest.mark.asyncio
    async def test_update_success(self, member_client: AsyncClient) -> None:
        updated = _make_project(project_name="Updated")
        with patch(
            "app.services.project_service.ProjectService.update_project",
            new_callable=AsyncMock, return_value=updated,
        ):
            resp = await member_client.put(
                "/api/v1/projects/proj-1",
                json={"project_name": "Updated"},
            )
        assert resp.status_code == 200
        assert resp.json()["data"]["project_name"] == "Updated"


class TestDeleteProject:
    @pytest.mark.asyncio
    async def test_delete_success(self, admin_client: AsyncClient) -> None:
        with patch(
            "app.services.project_service.ProjectService.delete_project",
            new_callable=AsyncMock, return_value=None,
        ):
            resp = await admin_client.delete("/api/v1/projects/proj-1")
        assert resp.status_code == 200
        assert resp.json()["success"] is True
class TestAddMember:
    @pytest.mark.asyncio
    async def test_add_member_success(self, member_client: AsyncClient) -> None:
        with patch(
            "app.services.project_service.ProjectService.add_member",
            new_callable=AsyncMock, return_value=_make_member(),
        ):
            resp = await member_client.post(
                "/api/v1/projects/proj-1/members",
                json={"user_name": "alice", "role": "dev"},
            )
        assert resp.status_code == 200
        assert resp.json()["data"]["user_name"] == "alice"


class TestRemoveMember:
    @pytest.mark.asyncio
    async def test_remove_member_success(self, member_client: AsyncClient) -> None:
        with patch(
            "app.services.project_service.ProjectService.remove_member",
            new_callable=AsyncMock, return_value=None,
        ):
            resp = await member_client.delete("/api/v1/projects/proj-1/members/mem-1")
        assert resp.status_code == 200
        assert resp.json()["success"] is True


class TestListMembers:
    @pytest.mark.asyncio
    async def test_list_members_success(self, member_client: AsyncClient) -> None:
        members = [_make_member(), _make_member(id="mem-2", user_name="bob")]
        with patch(
            "app.services.project_service.ProjectService.list_members",
            new_callable=AsyncMock, return_value=members,
        ):
            resp = await member_client.get("/api/v1/projects/proj-1/members")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert len(data) == 2
