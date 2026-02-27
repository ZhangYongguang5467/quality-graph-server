"""LDAP authentication provider."""

import asyncio
import logging

import ldap3

from app.config.settings_auth import AuthSettings
from app.exceptions.auth_exceptions import AuthenticationError
from app.services.strategies.auth.abstract_auth_provider import AuthResult, BaseAuthProvider

logger = logging.getLogger(__name__)


class LdapProvider(BaseAuthProvider):
    """Authenticates users against an LDAP server."""

    def __init__(self, auth_settings: AuthSettings) -> None:
        self.settings = auth_settings

    def _bind_and_search(self, username: str, password: str) -> AuthResult:
        """Synchronous LDAP bind + search (runs in thread)."""
        server = ldap3.Server(
            self.settings.LDAP_SERVER_URL,
            use_ssl=self.settings.LDAP_USE_SSL,
            get_info=ldap3.NONE,
        )

        # Admin bind to search for user DN
        conn = ldap3.Connection(
            server,
            user=self.settings.LDAP_BIND_DN,
            password=self.settings.LDAP_BIND_PASSWORD,
            auto_bind=True,
        )

        search_filter = self.settings.LDAP_SEARCH_FILTER.replace("{username}", username)
        conn.search(
            search_base=self.settings.LDAP_SEARCH_BASE,
            search_filter=search_filter,
            attributes=["uid", "mail", "cn", "displayName"],
        )

        if not conn.entries:
            conn.unbind()
            raise AuthenticationError(f"LDAP user not found: {username}")

        entry = conn.entries[0]
        user_dn = entry.entry_dn
        conn.unbind()

        # Rebind as the user to verify password
        user_conn = ldap3.Connection(server, user=user_dn, password=password)
        if not user_conn.bind():
            raise AuthenticationError(f"LDAP bind failed for user: {username}")
        user_conn.unbind()

        return AuthResult(
            username=username,
            email=str(entry.mail) if hasattr(entry, "mail") and entry.mail else None,
            display_name=str(entry.displayName) if hasattr(entry, "displayName") and entry.displayName else None,
            external_id=user_dn,
        )

    async def authenticate(self, **kwargs: str) -> AuthResult:
        """Authenticate via LDAP. Requires 'username' and 'password' kwargs."""
        username = kwargs.get("username", "")
        password = kwargs.get("password", "")
        if not username or not password:
            raise AuthenticationError("Username and password are required")

        try:
            return await asyncio.to_thread(self._bind_and_search, username, password)
        except AuthenticationError:
            raise
        except Exception as e:
            logger.exception("LDAP authentication error")
            raise AuthenticationError(
                f"LDAP authentication error: {e}", original_exception=e
            ) from e
