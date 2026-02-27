"""Project management API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.common.schemas import ApiResponse, PaginatedResponse
from app.database.database_setup import get_session
from app.dependencies.auth import get_current_user, require_admin, require_project_access
from app.models.user import User
from app.schemas.common import PaginationParams
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.schemas.project_member import MemberCreate, MemberResponse
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["Projects"])


def _get_service(session: AsyncSession = Depends(get_session)) -> ProjectService:
    return ProjectService(session)


@router.post("", response_model=ApiResponse[ProjectResponse])
async def create_project(
    data: ProjectCreate,
    _: User = Depends(require_admin),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[ProjectResponse]:
    project = await service.create_project(data)
    return ApiResponse(data=ProjectResponse.model_validate(project))


@router.get("", response_model=ApiResponse[PaginatedResponse[ProjectResponse]])
async def list_projects(
    pagination: PaginationParams = Depends(),
    _: User = Depends(get_current_user),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[PaginatedResponse[ProjectResponse]]:
    items, total = await service.list_projects(pagination.page, pagination.page_size)
    return ApiResponse(
        data=PaginatedResponse(
            items=[ProjectResponse.model_validate(p) for p in items],
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )
    )
@router.get("/{project_id}", response_model=ApiResponse[ProjectResponse])
async def get_project(
    project_id: str,
    _: User = Depends(require_project_access),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[ProjectResponse]:
    project = await service.get_project(project_id)
    return ApiResponse(data=ProjectResponse.model_validate(project))


@router.put("/{project_id}", response_model=ApiResponse[ProjectResponse])
async def update_project(
    project_id: str,
    data: ProjectUpdate,
    _: User = Depends(require_project_access),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[ProjectResponse]:
    project = await service.update_project(project_id, data)
    return ApiResponse(data=ProjectResponse.model_validate(project))


@router.delete("/{project_id}", response_model=ApiResponse[None])
async def delete_project(
    project_id: str,
    _: User = Depends(require_admin),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[None]:
    await service.delete_project(project_id)
    return ApiResponse(data=None)


@router.post("/{project_id}/members", response_model=ApiResponse[MemberResponse])
async def add_member(
    project_id: str,
    data: MemberCreate,
    _: User = Depends(require_project_access),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[MemberResponse]:
    member = await service.add_member(project_id, data)
    return ApiResponse(data=MemberResponse.model_validate(member))
@router.delete("/{project_id}/members/{member_id}", response_model=ApiResponse[None])
async def remove_member(
    project_id: str,
    member_id: str,
    _: User = Depends(require_project_access),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[None]:
    await service.remove_member(project_id, member_id)
    return ApiResponse(data=None)


@router.get("/{project_id}/members", response_model=ApiResponse[list[MemberResponse]])
async def list_members(
    project_id: str,
    _: User = Depends(require_project_access),
    service: ProjectService = Depends(_get_service),
) -> ApiResponse[list[MemberResponse]]:
    members = await service.list_members(project_id)
    return ApiResponse(data=[MemberResponse.model_validate(m) for m in members])
