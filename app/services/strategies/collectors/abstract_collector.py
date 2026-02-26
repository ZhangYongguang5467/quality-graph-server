from abc import ABC, abstractmethod
from typing import Any


class BaseCollector(ABC):
    """Abstract base class for metric collectors (Strategy Pattern)."""

    @abstractmethod
    async def collect(self, project_id: str) -> dict[str, Any]:
        """Collect quality metrics for a project.

        Args:
            project_id: The project identifier.

        Returns:
            Collected metrics as a dictionary.
        """
        ...
