"""Authentication-related enums."""

from enum import StrEnum


class AuthProvider(StrEnum):
    """Supported authentication providers."""

    LDAP = "ldap"
    GOOGLE = "google"


class UserRole(StrEnum):
    """User roles for RBAC."""

    ADMIN = "admin"
    MEMBER = "member"
