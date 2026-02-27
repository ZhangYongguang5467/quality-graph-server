"""Tests for BaseCollector Template Method pattern."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode
from app.services.strategies.collectors.abstract_collector import BaseCollector, CollectResult


class FakeCollector(BaseCollector):
    """Concrete collector for testing."""

    source_system: str = "fake"
    collect_type: str = "test"

    def __init__(self, session: AsyncMock, raw_data: dict[str, Any] | None = None) -> None:
        super().__init__(session)
        self._raw_data = raw_data if raw_data is not None else {"key": "value"}

    async def collect(
        self, project_id: str, stage_name: str, rule_code: str
    ) -> dict[str, Any]:
        return self._raw_data

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {"transformed": True, **raw_data}


class ErrorCollector(FakeCollector):
    """Collector that raises during collect."""

    async def collect(
        self, project_id: str, stage_name: str, rule_code: str
    ) -> dict[str, Any]:
        raise RuntimeError("connection refused")


class TransformErrorCollector(FakeCollector):
    """Collector that raises during transform."""

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        raise ValueError("bad data format")


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    return session


class TestExecuteHappyPath:
    """Test the full collect → validate → transform → save flow."""

    @pytest.mark.asyncio
    async def test_execute_returns_collect_result(self, mock_session: AsyncMock) -> None:
        collector = FakeCollector(mock_session)
        results = await collector.execute("proj-1", "dev_test", "R001")

        assert len(results) == 1
        result = results[0]
        assert isinstance(result, CollectResult)
        assert result.rule_code == "R001"
        assert result.stage_name == "dev_test"
        assert result.source_system == "fake"
        assert result.collect_type == "test"
        assert result.is_valid is True
        assert result.metric_data == {"transformed": True, "key": "value"}
        assert result.raw_data == {"key": "value"}

    @pytest.mark.asyncio
    async def test_execute_saves_metric_record(self, mock_session: AsyncMock) -> None:
        collector = FakeCollector(mock_session)
        await collector.execute("proj-1", "dev_test", "R001")

        mock_session.add.assert_called_once()
        mock_session.flush.assert_awaited_once()


class TestValidationFailure:
    """Test that invalid data produces is_valid=False and empty metric_data."""

    @pytest.mark.asyncio
    async def test_empty_raw_data_marks_invalid(self, mock_session: AsyncMock) -> None:
        collector = FakeCollector(mock_session, raw_data={})
        results = await collector.execute("proj-1", "dev_test", "R001")

        result = results[0]
        assert result.is_valid is False
        assert result.metric_data == {}

    @pytest.mark.asyncio
    async def test_invalid_result_still_saved(self, mock_session: AsyncMock) -> None:
        collector = FakeCollector(mock_session, raw_data={})
        await collector.execute("proj-1", "dev_test", "R001")

        mock_session.add.assert_called_once()


class TestCollectError:
    """Test that collect exceptions are wrapped in CollectorError."""

    @pytest.mark.asyncio
    async def test_collect_exception_wrapped(self, mock_session: AsyncMock) -> None:
        collector = ErrorCollector(mock_session)

        with pytest.raises(CollectorError) as exc_info:
            await collector.execute("proj-1", "dev_test", "R001")

        assert exc_info.value.error_code == ErrorCode.COLLECT_FAILED
        assert isinstance(exc_info.value.original_exception, RuntimeError)


class TestTransformError:
    """Test that transform exceptions are wrapped in CollectorError."""

    @pytest.mark.asyncio
    async def test_transform_exception_wrapped(self, mock_session: AsyncMock) -> None:
        collector = TransformErrorCollector(mock_session)

        with pytest.raises(CollectorError) as exc_info:
            await collector.execute("proj-1", "dev_test", "R001")

        assert exc_info.value.error_code == ErrorCode.COLLECT_TRANSFORM_FAILED
        assert isinstance(exc_info.value.original_exception, ValueError)
