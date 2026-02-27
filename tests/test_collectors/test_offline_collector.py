"""Tests for OfflineCollector."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode
from app.services.strategies.collectors.offline_collector import OfflineCollector


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def collector(mock_session: AsyncMock) -> OfflineCollector:
    c = OfflineCollector.__new__(OfflineCollector)
    c.session = mock_session
    c.metric_record_repo = MagicMock()
    c.metric_record_repo.create = AsyncMock()
    c.project_repo = AsyncMock()
    c.source_system = "offline"
    c.collect_type = "manual"
    c._pending_data = {}
    return c


def _make_project() -> MagicMock:
    project = MagicMock()
    project.current_stage = "dev_test"
    return project


class TestCollectErrors:
    """Test collect() error paths."""

    @pytest.mark.asyncio
    async def test_project_not_found(self, collector: OfflineCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=None)
        collector.set_data({"score": 90})
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("missing-id", "dev_test", "offline_code_review")
        assert exc_info.value.error_code == ErrorCode.RESOURCE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_invalid_rule_code_prefix(self, collector: OfflineCollector) -> None:
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "gitlab_commits")
        assert exc_info.value.error_code == ErrorCode.OFFLINE_DATA_INVALID

    @pytest.mark.asyncio
    async def test_empty_data(self, collector: OfflineCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "offline_code_review")
        assert exc_info.value.error_code == ErrorCode.OFFLINE_DATA_INVALID


class TestCollectSuccess:
    """Test collect() happy path."""

    @pytest.mark.asyncio
    async def test_returns_pending_data_with_rule_code(self, collector: OfflineCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        collector.set_data({"score": 95, "reviewer": "alice"})
        result = await collector.collect("proj-1", "dev_test", "offline_code_review")
        assert result["score"] == 95
        assert result["reviewer"] == "alice"
        assert result["_rule_code"] == "offline_code_review"


class TestTransform:
    """Test transform() strips internal fields."""

    def test_strips_internal_fields(self, collector: OfflineCollector) -> None:
        raw = {"score": 95, "reviewer": "alice", "_rule_code": "offline_code_review"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"score": 95, "reviewer": "alice"}

    def test_strips_multiple_internal_fields(self, collector: OfflineCollector) -> None:
        raw = {"count": 10, "_rule_code": "offline_test", "_internal": "hidden"}
        result = collector.transform(raw)
        assert result == {"count": 10}

    def test_empty_after_strip(self, collector: OfflineCollector) -> None:
        raw = {"_rule_code": "offline_test"}
        result = collector.transform(raw)
        assert result == {}


class TestExecuteFlow:
    """Test full execute() flow."""

    @pytest.mark.asyncio
    async def test_full_execute(self, collector: OfflineCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        collector.set_data({"score": 88, "notes": "looks good"})

        results = await collector.execute("proj-1", "dev_test", "offline_code_review")

        assert len(results) == 1
        result = results[0]
        assert result.rule_code == "offline_code_review"
        assert result.source_system == "offline"
        assert result.collect_type == "manual"
        assert result.is_valid is True
        assert result.metric_data == {"score": 88, "notes": "looks good"}
        assert "_rule_code" not in result.metric_data
