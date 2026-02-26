from abc import ABC, abstractmethod
from typing import Any


class BasePusher(ABC):
    """Abstract base class for notification pushers (Strategy Pattern)."""

    @abstractmethod
    async def push(self, project_id: str, data: dict[str, Any]) -> bool:
        """Push notification for a project.

        Args:
            project_id: The project identifier.
            data: Data to include in the notification.

        Returns:
            True if push succeeded.
        """
        ...
