"""Google OAuth2 authentication provider."""

import logging

from authlib.integrations.httpx_client import AsyncOAuth2Client

from app.config.settings_auth import AuthSettings
from app.exceptions.auth_exceptions import AuthenticationError
from app.services.strategies.auth.abstract_auth_provider import AuthResult, BaseAuthProvider

logger = logging.getLogger(__name__)

GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


class GoogleProvider(BaseAuthProvider):
    """Authenticates users via Google OAuth2 authorization code flow."""

    def __init__(self, auth_settings: AuthSettings) -> None:
        self.settings = auth_settings

    async def authenticate(self, **kwargs: str) -> AuthResult:
        """Exchange authorization code for tokens, then fetch user info.

        Requires 'code' kwarg. Optional 'redirect_uri' kwarg.
        """
        code = kwargs.get("code", "")
        if not code:
            raise AuthenticationError("Authorization code is required")

        redirect_uri = kwargs.get("redirect_uri") or self.settings.GOOGLE_REDIRECT_URI

        try:
            client = AsyncOAuth2Client(
                client_id=self.settings.GOOGLE_CLIENT_ID,
                client_secret=self.settings.GOOGLE_CLIENT_SECRET,
                redirect_uri=redirect_uri,
            )

            token = await client.fetch_token(
                GOOGLE_TOKEN_URL,
                code=code,
                grant_type="authorization_code",
            )
            if not token or "access_token" not in token:
                raise AuthenticationError("Failed to obtain Google access token")

            resp = await client.get(GOOGLE_USERINFO_URL)
            resp.raise_for_status()
            userinfo = resp.json()

            email = userinfo.get("email")
            if not email:
                raise AuthenticationError("Google account has no email")

            # Use email prefix as username
            username = email.split("@")[0]

            return AuthResult(
                username=username,
                email=email,
                display_name=userinfo.get("name"),
                external_id=userinfo.get("sub"),
                avatar_url=userinfo.get("picture"),
            )
        except AuthenticationError:
            raise
        except Exception as e:
            logger.exception("Google OAuth2 authentication error")
            raise AuthenticationError(
                f"Google authentication error: {e}", original_exception=e
            ) from e
