"""Authentication request/response schemas."""

from pydantic import BaseModel, Field


class LdapLoginRequest(BaseModel):
    """LDAP login request."""

    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1)


class GoogleLoginRequest(BaseModel):
    """Google OAuth2 login request (authorization code flow)."""

    code: str = Field(..., min_length=1)
    redirect_uri: str | None = None


class RefreshTokenRequest(BaseModel):
    """Token refresh request."""

    refresh_token: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """JWT token pair response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """User profile response."""

    id: str
    username: str
    email: str | None
    display_name: str | None
    auth_provider: str
    avatar_url: str | None
    is_admin: bool
    is_active: bool

    model_config = {"from_attributes": True}
