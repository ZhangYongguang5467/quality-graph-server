import logging

from app.exceptions.error_codes import ErrorCode, ErrorMessage


class AppException(Exception):
    """Base exception for the application."""

    default_logger = logging.getLogger(__name__)

    def __init__(
        self,
        message: str,
        *,
        logger: logging.Logger | None = None,
        original_exception: Exception | None = None,
        error_code: str | None = None,
        user_message: str | None = None,
        status_code: int = 500,
    ) -> None:
        super().__init__(message)
        self.original_exception = original_exception
        self.error_code = error_code
        self.user_message = user_message
        self.status_code = status_code

        log_message = f"{message}: {original_exception}" if original_exception else message
        (logger or self.default_logger).error(log_message)
        self.message = log_message

    def get_user_error(self) -> dict[str, str]:
        return {
            "code": self.error_code or ErrorCode.SYSTEM_ERROR,
            "message": self.user_message or ErrorMessage.get_message(ErrorCode.SYSTEM_ERROR),
        }


class DatabaseException(AppException):
    """Exception for database layer errors."""

    def __init__(self, message: str, **kwargs) -> None:  # type: ignore[no-untyped-def]
        super().__init__(message, **kwargs)


class RepositoryException(AppException):
    """Exception for repository layer errors."""

    def __init__(self, message: str, *, table_name: str = "", **kwargs) -> None:  # type: ignore[no-untyped-def]
        super().__init__(f"{message}: table_name->{table_name}", **kwargs)


class ServiceException(AppException):
    """Exception for service layer errors."""

    def __init__(self, message: str, **kwargs) -> None:  # type: ignore[no-untyped-def]
        super().__init__(message, **kwargs)
