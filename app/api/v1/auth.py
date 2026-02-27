"""Authentication API endpoints."""

from logging import getLogger

from fastapi import APIRouter, Depends

from app.api.common.schemas import ApiResponse
from app.dependencies.auth import get_auth_service, get_current_user
from app.models.user import User
from app.schemas.auth import (
    GoogleLoginRequest,
    LdapLoginRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

logger = getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login/ldap", response_model=ApiResponse[TokenResponse])
async def login_ldap(
    body: LdapLoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> ApiResponse[TokenResponse]:
    """Authenticate via LDAP and return JWT token pair."""
    tokens = await auth_service.login_ldap(body.username, body.password)
    return ApiResponse(success=True, data=TokenResponse(**tokens))


@router.post("/login/google", response_model=ApiResponse[TokenResponse])
async def login_google(
    body: GoogleLoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> ApiResponse[TokenResponse]:
    """Authenticate via Google OAuth2 and return JWT token pair."""
    tokens = await auth_service.login_google(body.code, body.redirect_uri)
    return ApiResponse(success=True, data=TokenResponse(**tokens))


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh_token(
    body: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> ApiResponse[TokenResponse]:
    """Refresh an expired access token using a valid refresh token."""
    tokens = await auth_service.refresh_token(body.refresh_token)
    return ApiResponse(success=True, data=TokenResponse(**tokens))


@router.get("/me", response_model=ApiResponse[UserResponse])
async def get_me(
    current_user: User = Depends(get_current_user),
) -> ApiResponse[UserResponse]:
    """Return the currently authenticated user's profile."""
    return ApiResponse(success=True, data=UserResponse.model_validate(current_user))
