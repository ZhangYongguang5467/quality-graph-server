"""Authentication settings: JWT, LDAP, Google OAuth2."""

from pydantic_settings import BaseSettings


class AuthSettings(BaseSettings):
    """Authentication configuration loaded from environment variables."""

    # JWT
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    # Enabled auth providers (comma-separated: "ldap,google")
    AUTH_PROVIDERS: str = "ldap"

    # LDAP
    LDAP_SERVER_URL: str = "ldap://localhost:389"
    LDAP_BIND_DN: str = "cn=admin,dc=example,dc=com"
    LDAP_BIND_PASSWORD: str = ""
    LDAP_SEARCH_BASE: str = "ou=users,dc=example,dc=com"
    LDAP_SEARCH_FILTER: str = "(uid={username})"
    LDAP_USE_SSL: bool = False

    # Google OAuth2
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/login/google/callback"

    model_config = {"env_file": ".env", "extra": "ignore"}
