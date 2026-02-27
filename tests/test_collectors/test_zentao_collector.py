"""Tests for ZenTaoCollector."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode
from app.services.strategies.collectors.zentao_collector import ZenTaoCollector


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def collector(mock_session: AsyncMock) -> ZenTaoCollector:
    with patch.object(ZenTaoCollector, "__init__", lambda self, s: None):
        c = ZenTaoCollector(mock_session)
    c.session = mock_session
    c.metric_record_repo = MagicMock()
    c.metric_record_repo.create = AsyncMock()
    c.metric_record_repo.get_latest_by_rule_code = AsyncMock(return_value=None)
    c.zentao_url = "https://zentao.example.com"
    c.zentao_token = "test-token"
    c.project_repo = AsyncMock()
    c.source_system = "zentao"
    c.collect_type = "api"
    return c


def _make_project(zentao_project_id: str | None = "10") -> MagicMock:
    project = MagicMock()
    project.zentao_project_id = zentao_project_id
    project.current_stage = "dev_test"
    return project


class TestCollectErrors:
    """Test collect() error paths."""

    @pytest.mark.asyncio
    async def test_project_not_found(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=None)
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("missing-id", "dev_test", "zentao_bug_stats")
        assert exc_info.value.error_code == ErrorCode.RESOURCE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_zentao_project_id_missing(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project(None))
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "zentao_bug_stats")
        assert exc_info.value.error_code == ErrorCode.ZENTAO_PROJECT_NOT_CONFIGURED

    @pytest.mark.asyncio
    async def test_unknown_rule_code(self, collector: ZenTaoCollector) -> None:
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "unknown_rule")
        assert exc_info.value.error_code == ErrorCode.COLLECT_FAILED


class TestBugStats:
    """Test _collect_bug_stats handler."""

    @pytest.mark.asyncio
    async def test_computes_correct_stats(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        bugs = [
            {"id": 1, "status": "active", "resolution": ""},
            {"id": 2, "status": "resolved", "resolution": "fixed"},
            {"id": 3, "status": "resolved", "resolution": "duplicate"},
            {"id": 4, "status": "active", "resolution": ""},
            {"id": 5, "status": "resolved", "resolution": "bydesign"},
        ]
        api_response = {"bugs": bugs}
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = api_response

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "zentao_bug_stats")

        assert result["total"] == 5
        assert result["invalid"] == 2  # duplicate + bydesign
        assert result["valid"] == 3
        assert result["active"] == 2
        assert result["valid_rate"] == 60.0
        assert result["active_rate"] == 40.0


class TestBugDefectDensity:
    """Test _collect_bug_defect_density handler."""

    @pytest.mark.asyncio
    async def test_computes_density_with_ncloc(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        bugs = [
            {"id": 1, "status": "active", "resolution": ""},
            {"id": 2, "status": "resolved", "resolution": "fixed"},
            {"id": 3, "status": "resolved", "resolution": "duplicate"},
        ]
        api_response = {"bugs": bugs}
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = api_response

        ncloc_record = MagicMock()
        ncloc_record.metric_data = {"ncloc": "10000"}
        collector.metric_record_repo.get_latest_by_rule_code = AsyncMock(
            return_value=ncloc_record
        )

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "zentao_bug_defect_density")

        # valid = 2 (total 3 - 1 duplicate), density = 2/10000*1000 = 0.2
        assert result["valid_bug_count"] == 2
        assert result["ncloc"] == 10000
        assert result["defect_density"] == 0.2

    @pytest.mark.asyncio
    async def test_zero_ncloc_returns_zero(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        bugs = [{"id": 1, "status": "active", "resolution": ""}]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"bugs": bugs}

        collector.metric_record_repo.get_latest_by_rule_code = AsyncMock(return_value=None)

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "zentao_bug_defect_density")

        assert result["ncloc"] == 0
        assert result["defect_density"] == 0.0


class TestTaskStatus:
    """Test _collect_task_status handler."""

    @pytest.mark.asyncio
    async def test_computes_status_distribution(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        tasks = [
            {"id": 1, "status": "done"},
            {"id": 2, "status": "doing"},
            {"id": 3, "status": "done"},
            {"id": 4, "status": "wait"},
        ]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"tasks": tasks}

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "zentao_task_status")

        assert result["total"] == 4
        assert result["status_distribution"] == {"done": 2, "doing": 1, "wait": 1}


class TestAllBugsClosed:
    """Test _collect_all_bugs_closed handler."""

    @pytest.mark.asyncio
    async def test_all_closed(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"bugs": []}

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "zentao_all_bugs_closed")

        assert result["all_closed"] is True
        assert result["active_count"] == 0

    @pytest.mark.asyncio
    async def test_has_active_bugs(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"bugs": [{"id": 1}, {"id": 2}]}

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "zentao_all_bugs_closed")

        assert result["all_closed"] is False
        assert result["active_count"] == 2


class TestBugResolution:
    """Test _collect_bug_resolution handler."""

    @pytest.mark.asyncio
    async def test_computes_resolution_distribution(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        bugs = [
            {"id": 1, "resolution": "fixed"},
            {"id": 2, "resolution": "fixed"},
            {"id": 3, "resolution": "duplicate"},
            {"id": 4, "resolution": "bydesign"},
            {"id": 5, "resolution": ""},
        ]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"bugs": bugs}

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "zentao_bug_resolution")

        assert result["total"] == 5
        assert result["resolution_distribution"] == {
            "fixed": 2,
            "duplicate": 1,
            "bydesign": 1,
            "": 1,
        }


class TestTransform:
    """Test transform() strips _rule_code and returns clean data."""

    def test_strips_rule_code_bug_stats(self, collector: ZenTaoCollector) -> None:
        raw = {
            "total": 5, "invalid": 2, "valid": 3,
            "active": 2, "valid_rate": 60.0, "active_rate": 40.0,
            "_rule_code": "zentao_bug_stats",
        }
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result["total"] == 5
        assert result["valid_rate"] == 60.0

    def test_strips_rule_code_defect_density(self, collector: ZenTaoCollector) -> None:
        raw = {
            "valid_bug_count": 2, "ncloc": 10000, "defect_density": 0.2,
            "_rule_code": "zentao_bug_defect_density",
        }
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"valid_bug_count": 2, "ncloc": 10000, "defect_density": 0.2}

    def test_strips_rule_code_task_status(self, collector: ZenTaoCollector) -> None:
        raw = {
            "total": 4, "status_distribution": {"done": 2, "doing": 1, "wait": 1},
            "_rule_code": "zentao_task_status",
        }
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result["status_distribution"] == {"done": 2, "doing": 1, "wait": 1}

    def test_strips_rule_code_all_bugs_closed(self, collector: ZenTaoCollector) -> None:
        raw = {"all_closed": True, "active_count": 0, "_rule_code": "zentao_all_bugs_closed"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"all_closed": True, "active_count": 0}

    def test_strips_rule_code_bug_resolution(self, collector: ZenTaoCollector) -> None:
        raw = {
            "total": 3, "resolution_distribution": {"fixed": 2, "duplicate": 1},
            "_rule_code": "zentao_bug_resolution",
        }
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result["resolution_distribution"] == {"fixed": 2, "duplicate": 1}


class TestExecuteFlow:
    """Test full execute() flow with mocked HTTP and session."""

    @pytest.mark.asyncio
    async def test_full_execute(self, collector: ZenTaoCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        bugs = [
            {"id": 1, "status": "active", "resolution": ""},
            {"id": 2, "status": "resolved", "resolution": "fixed"},
            {"id": 3, "status": "resolved", "resolution": "duplicate"},
        ]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"bugs": bugs}

        with patch("app.services.strategies.collectors.zentao_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            results = await collector.execute("proj-1", "dev_test", "zentao_bug_stats")

        assert len(results) == 1
        result = results[0]
        assert result.rule_code == "zentao_bug_stats"
        assert result.source_system == "zentao"
        assert result.is_valid is True
        assert result.metric_data["total"] == 3
        assert result.metric_data["valid"] == 2
        assert "_rule_code" not in result.metric_data
