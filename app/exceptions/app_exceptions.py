from app.exceptions.base_exceptions import ServiceException


class StageTransitionError(ServiceException):
    """Raised when an invalid stage transition is attempted."""

    pass


class CollectorError(ServiceException):
    """Raised when a collector fails to gather metrics."""

    pass


class PusherError(ServiceException):
    """Raised when a pusher fails to send notifications."""

    pass
