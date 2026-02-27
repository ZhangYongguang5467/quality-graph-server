"""Authentication dependencies for FastAPI."""

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.database.database_setup import get_session
from app.exceptions.auth_exceptions import AuthenticationError, AuthorizationError
from app.models.user import User
from app.services.auth_service import AuthService


def get_auth_service(
    session: AsyncSession = Depends(get_session),
) -> AuthService:
    """Provide an AuthService instance."""
    return AuthService(session=session, auth_settings=settings.auth)


async def get_current_user(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    """Extract and validate JWT from Authorization header."""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise AuthenticationError("Missing or invalid Authorization header")
    token = auth_header.removeprefix("Bearer ").strip()
    return await auth_service.get_current_user(token)


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the current user is an admin."""
    if not current_user.is_admin:
        raise AuthorizationError("Admin access required")
    return current_user


async def require_project_access(
    project_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> User:
    """Ensure the current user is admin or a member of the given project."""
    if current_user.is_admin:
        return current_user

    from sqlalchemy import select

    from app.models.project import ProjectMember

    stmt = select(ProjectMember).where(
        ProjectMember.project_id == project_id,
        ProjectMember.user_name == current_user.username,
    )
    result = await session.execute(stmt)
    if not result.scalar_one_or_none():
        raise AuthorizationError("You do not have access to this project")
    return current_user
