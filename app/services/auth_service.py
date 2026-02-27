"""Authentication service: JWT sign/verify, login, refresh, user auto-creation."""

import logging
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings_auth import AuthSettings
from app.enums.auth import AuthProvider
from app.exceptions.auth_exceptions import (
    AuthenticationError,
    TokenExpiredError,
    TokenInvalidError,
)
from app.models.repositories.user_repository import UserRepository
from app.models.user import User
from app.services.strategies.auth.abstract_auth_provider import AuthResult, BaseAuthProvider
from app.services.strategies.auth.google_provider import GoogleProvider
from app.services.strategies.auth.ldap_provider import LdapProvider

logger = logging.getLogger(__name__)


class AuthService:
    """Handles authentication, token management, and user auto-creation."""

    def __init__(self, session: AsyncSession, auth_settings: AuthSettings) -> None:
        self.session = session
        self.settings = auth_settings
        self.user_repo = UserRepository(session)
        self._providers: dict[str, BaseAuthProvider] = self._build_providers()

    def _build_providers(self) -> dict[str, BaseAuthProvider]:
        """Dynamically load auth providers based on AUTH_PROVIDERS config."""
        enabled = [p.strip() for p in self.settings.AUTH_PROVIDERS.split(",") if p.strip()]
        providers: dict[str, BaseAuthProvider] = {}
        for name in enabled:
            if name == AuthProvider.LDAP.value:
                providers[name] = LdapProvider(self.settings)
            elif name == AuthProvider.GOOGLE.value:
                providers[name] = GoogleProvider(self.settings)
            else:
                logger.warning(f"Unknown auth provider: {name}")
        return providers

    # -- JWT helpers --

    def _create_token(self, subject: str, token_type: str, expires_minutes: int) -> str:
        expire = datetime.now(UTC) + timedelta(minutes=expires_minutes)
        payload = {"sub": subject, "type": token_type, "exp": expire}
        return jwt.encode(payload, self.settings.JWT_SECRET_KEY, algorithm=self.settings.JWT_ALGORITHM)

    def create_token_pair(self, username: str) -> dict[str, str]:
        """Create an access + refresh token pair."""
        access = self._create_token(username, "access", self.settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        refresh = self._create_token(username, "refresh", self.settings.JWT_REFRESH_TOKEN_EXPIRE_MINUTES)
        return {"access_token": access, "refresh_token": refresh, "token_type": "bearer"}

    def decode_token(self, token: str, expected_type: str = "access") -> str:
        """Decode and validate a JWT. Returns the subject (username)."""
        try:
            payload = jwt.decode(token, self.settings.JWT_SECRET_KEY, algorithms=[self.settings.JWT_ALGORITHM])
        except JWTError as e:
            if "expired" in str(e).lower():
                raise TokenExpiredError() from e
            raise TokenInvalidError() from e

        token_type = payload.get("type")
        subject = payload.get("sub")
        if token_type != expected_type or not subject:
            raise TokenInvalidError()
        return subject

    # -- User auto-creation --

    async def _get_or_create_user(self, auth_result: AuthResult, provider: str) -> User:
        """Find existing user by username or create a new one."""
        user = await self.user_repo.get_by_username(auth_result.username)
        if user:
            # Update fields that may have changed
            update_data: dict[str, str | None] = {}
            if auth_result.email and auth_result.email != user.email:
                update_data["email"] = auth_result.email
            if auth_result.display_name and auth_result.display_name != user.display_name:
                update_data["display_name"] = auth_result.display_name
            if auth_result.avatar_url and auth_result.avatar_url != user.avatar_url:
                update_data["avatar_url"] = auth_result.avatar_url
            if update_data:
                await self.user_repo.update(user, update_data)
            return user

        new_user = User(
            username=auth_result.username,
            email=auth_result.email,
            display_name=auth_result.display_name,
            auth_provider=provider,
            external_id=auth_result.external_id,
            avatar_url=auth_result.avatar_url,
        )
        return await self.user_repo.create(new_user)

    # -- Public API --

    async def login_ldap(self, username: str, password: str) -> dict[str, str]:
        """Authenticate via LDAP and return token pair."""
        provider = self._providers.get(AuthProvider.LDAP.value)
        if not provider:
            raise AuthenticationError("LDAP provider is not enabled")
        auth_result = await provider.authenticate(username=username, password=password)
        user = await self._get_or_create_user(auth_result, AuthProvider.LDAP.value)
        if not user.is_active:
            raise AuthenticationError("User account is deactivated")
        await self.session.commit()
        return self.create_token_pair(user.username)

    async def login_google(self, code: str, redirect_uri: str | None = None) -> dict[str, str]:
        """Authenticate via Google OAuth2 and return token pair."""
        provider = self._providers.get(AuthProvider.GOOGLE.value)
        if not provider:
            raise AuthenticationError("Google provider is not enabled")
        kwargs: dict[str, str] = {"code": code}
        if redirect_uri:
            kwargs["redirect_uri"] = redirect_uri
        auth_result = await provider.authenticate(**kwargs)
        user = await self._get_or_create_user(auth_result, AuthProvider.GOOGLE.value)
        if not user.is_active:
            raise AuthenticationError("User account is deactivated")
        await self.session.commit()
        return self.create_token_pair(user.username)

    async def refresh_token(self, refresh_token: str) -> dict[str, str]:
        """Validate refresh token and issue a new token pair."""
        username = self.decode_token(refresh_token, expected_type="refresh")
        user = await self.user_repo.get_by_username(username)
        if not user or not user.is_active:
            raise AuthenticationError("User not found or deactivated")
        return self.create_token_pair(username)

    async def get_current_user(self, token: str) -> User:
        """Decode access token and return the User entity."""
        username = self.decode_token(token, expected_type="access")
        user = await self.user_repo.get_by_username(username)
        if not user or not user.is_active:
            raise AuthenticationError("User not found or deactivated")
        return user
