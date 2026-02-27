"""Authentication and authorization exceptions."""

from app.exceptions.base_exceptions import AppException
from app.exceptions.error_codes import ErrorCode, ErrorMessage


class AuthenticationError(AppException):
    """Raised when authentication fails (401)."""

    def __init__(self, message: str = "Authentication failed", **kwargs) -> None:  # type: ignore[no-untyped-def]
        super().__init__(
            message,
            error_code=ErrorCode.AUTHENTICATION_ERROR,
            user_message=ErrorMessage.get_message(ErrorCode.AUTHENTICATION_ERROR),
            status_code=401,
            **kwargs,
        )


class AuthorizationError(AppException):
    """Raised when authorization fails (403)."""

    def __init__(self, message: str = "Permission denied", **kwargs) -> None:  # type: ignore[no-untyped-def]
        super().__init__(
            message,
            error_code=ErrorCode.AUTHORIZATION_ERROR,
            user_message=ErrorMessage.get_message(ErrorCode.AUTHORIZATION_ERROR),
            status_code=403,
            **kwargs,
        )


class TokenExpiredError(AuthenticationError):
    """Raised when a JWT token has expired."""

    def __init__(self) -> None:
        super().__init__(message="Token has expired")


class TokenInvalidError(AuthenticationError):
    """Raised when a JWT token is invalid."""

    def __init__(self) -> None:
        super().__init__(message="Token is invalid")
