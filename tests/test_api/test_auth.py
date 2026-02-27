"""Tests for auth API endpoints."""

from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.config.settings_auth import AuthSettings
from app.dependencies.auth import get_auth_service, get_current_user
from app.main import app
from app.models.user import User
from app.services.auth_service import AuthService


@pytest.fixture
def auth_settings() -> AuthSettings:
    return AuthSettings(
        JWT_SECRET_KEY="test-secret-key",
        JWT_ALGORITHM="HS256",
        AUTH_PROVIDERS="ldap,google",
    )


def _mock_auth_service() -> AsyncMock:
    """Create a mock AuthService."""
    return AsyncMock(spec=AuthService)


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


class TestLoginLdapEndpoint:
    """Test POST /api/v1/auth/login/ldap."""

    @pytest.mark.asyncio
    async def test_login_ldap_success(self, client: AsyncClient) -> None:
        tokens = {"access_token": "at", "refresh_token": "rt", "token_type": "bearer"}
        mock_svc = _mock_auth_service()
        mock_svc.login_ldap = AsyncMock(return_value=tokens)
        app.dependency_overrides[get_auth_service] = lambda: mock_svc

        resp = await client.post(
            "/api/v1/auth/login/ldap",
            json={"username": "user1", "password": "pass1"},
        )

        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["data"]["access_token"] == "at"

    @pytest.mark.asyncio
    async def test_login_ldap_missing_fields(self, client: AsyncClient) -> None:
        resp = await client.post("/api/v1/auth/login/ldap", json={"username": ""})
        assert resp.status_code == 422


class TestLoginGoogleEndpoint:
    """Test POST /api/v1/auth/login/google."""

    @pytest.mark.asyncio
    async def test_login_google_success(self, client: AsyncClient) -> None:
        tokens = {"access_token": "gat", "refresh_token": "grt", "token_type": "bearer"}
        mock_svc = _mock_auth_service()
        mock_svc.login_google = AsyncMock(return_value=tokens)
        app.dependency_overrides[get_auth_service] = lambda: mock_svc

        resp = await client.post(
            "/api/v1/auth/login/google",
            json={"code": "google-auth-code"},
        )

        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["data"]["access_token"] == "gat"


class TestRefreshEndpoint:
    """Test POST /api/v1/auth/refresh."""

    @pytest.mark.asyncio
    async def test_refresh_success(self, client: AsyncClient) -> None:
        tokens = {"access_token": "new_at", "refresh_token": "new_rt", "token_type": "bearer"}
        mock_svc = _mock_auth_service()
        mock_svc.refresh_token = AsyncMock(return_value=tokens)
        app.dependency_overrides[get_auth_service] = lambda: mock_svc

        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "old_rt"},
        )

        assert resp.status_code == 200
        assert resp.json()["data"]["access_token"] == "new_at"


class TestMeEndpoint:
    """Test GET /api/v1/auth/me."""

    @pytest.mark.asyncio
    async def test_me_success(self, client: AsyncClient) -> None:
        user = User(
            id="uid-1",
            username="testuser",
            email="test@example.com",
            display_name="Test User",
            auth_provider="ldap",
            is_admin=False,
            is_active=True,
        )
        app.dependency_overrides[get_current_user] = lambda: user

        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer fake-token"},
        )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["username"] == "testuser"
        assert data["email"] == "test@example.com"

    @pytest.mark.asyncio
    async def test_me_no_auth_header(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401
