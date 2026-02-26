from abc import ABC, abstractmethod
from typing import Any


class BaseSchemasTransformer(ABC):
    """Base class for transforming between ORM models and API schemas."""

    @abstractmethod
    def to_response(self, entity: Any) -> Any:
        """Convert an ORM entity to an API response schema."""
        ...

    @abstractmethod
    def to_entity(self, schema: Any) -> dict[str, Any]:
        """Convert an API request schema to a dict for ORM creation."""
        ...
