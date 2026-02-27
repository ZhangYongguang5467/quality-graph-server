"""Abstract authentication provider."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AuthResult:
    """Result returned by an auth provider after successful authentication."""

    username: str
    email: str | None = None
    display_name: str | None = None
    external_id: str | None = None
    avatar_url: str | None = None


class BaseAuthProvider(ABC):
    """Base class for authentication providers (Strategy Pattern)."""

    @abstractmethod
    async def authenticate(self, **kwargs: str) -> AuthResult:
        """Authenticate a user and return an AuthResult.

        Raises AuthenticationError on failure.
        """
