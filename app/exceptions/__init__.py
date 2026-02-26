from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.common.schemas import ApiResponse, ErrorResponse
from app.exceptions.base_exceptions import AppException


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI app."""

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        error = exc.get_user_error()
        return JSONResponse(
            status_code=exc.status_code,
            content=ApiResponse(
                success=False,
                error=ErrorResponse(code=error["code"], message=error["message"]).model_dump(),
            ).model_dump(),
        )
