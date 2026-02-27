"""Tests for AuthService."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.config.settings_auth import AuthSettings
from app.exceptions.auth_exceptions import (
    AuthenticationError,
    TokenExpiredError,
    TokenInvalidError,
)
from app.models.user import User
from app.services.auth_service import AuthService
from app.services.strategies.auth.abstract_auth_provider import AuthResult


@pytest.fixture
def auth_settings() -> AuthSettings:
    return AuthSettings(
        JWT_SECRET_KEY="test-secret-key",
        JWT_ALGORITHM="HS256",
        JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30,
        JWT_REFRESH_TOKEN_EXPIRE_MINUTES=10080,
        AUTH_PROVIDERS="ldap,google",
    )


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def auth_service(mock_session: AsyncMock, auth_settings: AuthSettings) -> AuthService:
    return AuthService(session=mock_session, auth_settings=auth_settings)


class TestTokenOperations:
    """Test JWT token creation and decoding."""

    def test_create_token_pair(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("testuser")
        assert "access_token" in tokens
        assert "refresh_token" in tokens
        assert tokens["token_type"] == "bearer"

    def test_decode_access_token(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("testuser")
        username = auth_service.decode_token(tokens["access_token"], expected_type="access")
        assert username == "testuser"

    def test_decode_refresh_token(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("testuser")
        username = auth_service.decode_token(tokens["refresh_token"], expected_type="refresh")
        assert username == "testuser"

    def test_decode_wrong_type_raises(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("testuser")
        with pytest.raises(TokenInvalidError):
            auth_service.decode_token(tokens["access_token"], expected_type="refresh")

    def test_decode_invalid_token_raises(self, auth_service: AuthService) -> None:
        with pytest.raises(TokenInvalidError):
            auth_service.decode_token("not.a.valid.token", expected_type="access")

    def test_decode_expired_token_raises(self, auth_settings: AuthSettings, mock_session: AsyncMock) -> None:
        auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = -1
        svc = AuthService(session=mock_session, auth_settings=auth_settings)
        tokens = svc.create_token_pair("testuser")
        with pytest.raises(TokenExpiredError):
            svc.decode_token(tokens["access_token"], expected_type="access")


class TestLoginLdap:
    """Test LDAP login flow."""

    @pytest.mark.asyncio
    async def test_login_ldap_new_user(self, auth_service: AuthService) -> None:
        auth_result = AuthResult(username="ldapuser", email="ldap@example.com", display_name="LDAP User")
        ldap_provider = auth_service._providers["ldap"]

        with (
            patch.object(ldap_provider, "authenticate", new_callable=AsyncMock, return_value=auth_result),
            patch.object(auth_service.user_repo, "get_by_username", new_callable=AsyncMock, return_value=None),
        ):
            created_user = User(username="ldapuser", email="ldap@example.com", is_active=True)
            with patch.object(auth_service.user_repo, "create", new_callable=AsyncMock, return_value=created_user):
                tokens = await auth_service.login_ldap("ldapuser", "password123")

        assert "access_token" in tokens
        assert "refresh_token" in tokens

    @pytest.mark.asyncio
    async def test_login_ldap_existing_user(self, auth_service: AuthService) -> None:
        auth_result = AuthResult(username="ldapuser", email="ldap@example.com")
        existing_user = User(username="ldapuser", email="ldap@example.com", is_active=True)
        ldap_provider = auth_service._providers["ldap"]

        with (
            patch.object(ldap_provider, "authenticate", new_callable=AsyncMock, return_value=auth_result),
            patch.object(auth_service.user_repo, "get_by_username", new_callable=AsyncMock, return_value=existing_user),
        ):
            tokens = await auth_service.login_ldap("ldapuser", "password123")

        assert "access_token" in tokens

    @pytest.mark.asyncio
    async def test_login_ldap_inactive_user_raises(self, auth_service: AuthService) -> None:
        auth_result = AuthResult(username="ldapuser")
        inactive_user = User(username="ldapuser", is_active=False)
        ldap_provider = auth_service._providers["ldap"]

        with (
            patch.object(ldap_provider, "authenticate", new_callable=AsyncMock, return_value=auth_result),
            patch.object(auth_service.user_repo, "get_by_username", new_callable=AsyncMock, return_value=inactive_user),
            pytest.raises(AuthenticationError, match="deactivated"),
        ):
            await auth_service.login_ldap("ldapuser", "password123")


class TestLoginGoogle:
    """Test Google OAuth2 login flow."""

    @pytest.mark.asyncio
    async def test_login_google_new_user(self, auth_service: AuthService) -> None:
        auth_result = AuthResult(username="googleuser", email="google@example.com", external_id="12345")
        google_provider = auth_service._providers["google"]

        with (
            patch.object(google_provider, "authenticate", new_callable=AsyncMock, return_value=auth_result),
            patch.object(auth_service.user_repo, "get_by_username", new_callable=AsyncMock, return_value=None),
        ):
            created_user = User(username="googleuser", email="google@example.com", is_active=True)
            with patch.object(auth_service.user_repo, "create", new_callable=AsyncMock, return_value=created_user):
                tokens = await auth_service.login_google("auth-code-123")

        assert "access_token" in tokens

    @pytest.mark.asyncio
    async def test_login_google_disabled_raises(self, mock_session: AsyncMock) -> None:
        svc = AuthService(session=mock_session, auth_settings=AuthSettings(AUTH_PROVIDERS="ldap"))
        with pytest.raises(AuthenticationError, match="not enabled"):
            await svc.login_google("auth-code-123")


class TestRefreshToken:
    """Test token refresh flow."""

    @pytest.mark.asyncio
    async def test_refresh_token_success(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("testuser")
        active_user = User(username="testuser", is_active=True)

        with patch.object(auth_service.user_repo, "get_by_username", new_callable=AsyncMock, return_value=active_user):
            new_tokens = await auth_service.refresh_token(tokens["refresh_token"])

        assert "access_token" in new_tokens
        assert "refresh_token" in new_tokens
        assert new_tokens["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_refresh_with_access_token_raises(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("testuser")
        with pytest.raises(TokenInvalidError):
            await auth_service.refresh_token(tokens["access_token"])


class TestGetCurrentUser:
    """Test get_current_user."""

    @pytest.mark.asyncio
    async def test_get_current_user_success(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("testuser")
        user = User(username="testuser", is_active=True)

        with patch.object(auth_service.user_repo, "get_by_username", new_callable=AsyncMock, return_value=user):
            result = await auth_service.get_current_user(tokens["access_token"])

        assert result.username == "testuser"

    @pytest.mark.asyncio
    async def test_get_current_user_not_found_raises(self, auth_service: AuthService) -> None:
        tokens = auth_service.create_token_pair("ghost")

        with (
            patch.object(auth_service.user_repo, "get_by_username", new_callable=AsyncMock, return_value=None),
            pytest.raises(AuthenticationError, match="not found"),
        ):
            await auth_service.get_current_user(tokens["access_token"])
