"""Tests for ConfluenceCollector."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode
from app.services.strategies.collectors.confluence_collector import ConfluenceCollector


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def collector(mock_session: AsyncMock) -> ConfluenceCollector:
    with patch.object(ConfluenceCollector, "__init__", lambda self, s: None):
        c = ConfluenceCollector(mock_session)
    c.session = mock_session
    c.metric_record_repo = MagicMock()
    c.metric_record_repo.create = AsyncMock()
    c.confluence_url = "https://confluence.example.com"
    c.confluence_token = "test-token"
    c.project_repo = AsyncMock()
    c.source_system = "confluence"
    c.collect_type = "api"
    return c


def _make_project(confluence_space_key: str | None = "PROJ") -> MagicMock:
    project = MagicMock()
    project.confluence_space_key = confluence_space_key
    project.current_stage = "dev_test"
    return project


class TestCollectErrors:
    """Test collect() error paths."""

    @pytest.mark.asyncio
    async def test_project_not_found(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=None)
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("missing-id", "dev_test", "confluence_space_naming")
        assert exc_info.value.error_code == ErrorCode.RESOURCE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_space_key_missing(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project(None))
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "confluence_space_naming")
        assert exc_info.value.error_code == ErrorCode.CONFLUENCE_SPACE_NOT_CONFIGURED

    @pytest.mark.asyncio
    async def test_unknown_rule_code(self, collector: ConfluenceCollector) -> None:
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "unknown_rule")
        assert exc_info.value.error_code == ErrorCode.COLLECT_FAILED


class TestSpaceNaming:
    """Test _collect_space_naming handler."""

    @pytest.mark.asyncio
    async def test_returns_space_name_and_key(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"key": "PROJ", "name": "My Project Space"}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_space_naming")

        assert result["name"] == "My Project Space"
        assert result["key"] == "PROJ"


class TestDocumentsCount:
    """Test _collect_documents_count handler."""

    @pytest.mark.asyncio
    async def test_returns_document_count(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"results": [], "size": 42}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_documents_count")

        assert result["count"] == 42


class TestDualTrackRoadmap:
    """Test _collect_dual_track_roadmap handler."""

    @pytest.mark.asyncio
    async def test_page_exists(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"results": [{"id": "123", "title": "双轨制版本路线图"}]}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_dual_track_roadmap")

        assert result["exists"] is True

    @pytest.mark.asyncio
    async def test_page_not_exists(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"results": []}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_dual_track_roadmap")

        assert result["exists"] is False


class TestQaUpload:
    """Test _collect_qa_upload handler."""

    @pytest.mark.asyncio
    async def test_page_exists(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"results": [{"id": "456", "title": "Q&A"}]}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_qa_upload")

        assert result["exists"] is True

    @pytest.mark.asyncio
    async def test_page_not_exists(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"results": []}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_qa_upload")

        assert result["exists"] is False


class TestTestScriptJson:
    """Test _collect_test_script_json handler."""

    @pytest.mark.asyncio
    async def test_json_files_exist(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {
            "results": [
                {"title": "test_script.json"},
                {"title": "readme.md"},
                {"title": "data.json"},
            ]
        }

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_test_script_json")

        assert result["exists"] is True
        assert result["files"] == ["test_script.json", "data.json"]

    @pytest.mark.asyncio
    async def test_no_json_files(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"results": [{"title": "readme.md"}]}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "confluence_test_script_json")

        assert result["exists"] is False
        assert result["files"] == []


class TestTransform:
    """Test transform() strips _rule_code and returns clean data."""

    def test_strips_rule_code_space_naming(self, collector: ConfluenceCollector) -> None:
        raw = {"name": "My Space", "key": "PROJ", "_rule_code": "confluence_space_naming"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"name": "My Space", "key": "PROJ"}

    def test_strips_rule_code_documents_count(self, collector: ConfluenceCollector) -> None:
        raw = {"count": 42, "_rule_code": "confluence_documents_count"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"count": 42}

    def test_strips_rule_code_dual_track_roadmap(self, collector: ConfluenceCollector) -> None:
        raw = {"exists": True, "_rule_code": "confluence_dual_track_roadmap"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"exists": True}

    def test_strips_rule_code_qa_upload(self, collector: ConfluenceCollector) -> None:
        raw = {"exists": False, "_rule_code": "confluence_qa_upload"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"exists": False}

    def test_strips_rule_code_test_script_json(self, collector: ConfluenceCollector) -> None:
        raw = {"exists": True, "files": ["a.json"], "_rule_code": "confluence_test_script_json"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"exists": True, "files": ["a.json"]}


class TestExecuteFlow:
    """Test full execute() flow with mocked HTTP and session."""

    @pytest.mark.asyncio
    async def test_full_execute(self, collector: ConfluenceCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = {"key": "PROJ", "name": "My Project Space"}

        with patch("app.services.strategies.collectors.confluence_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            results = await collector.execute("proj-1", "dev_test", "confluence_space_naming")

        assert len(results) == 1
        result = results[0]
        assert result.rule_code == "confluence_space_naming"
        assert result.source_system == "confluence"
        assert result.is_valid is True
        assert result.metric_data["name"] == "My Project Space"
        assert result.metric_data["key"] == "PROJ"
        assert "_rule_code" not in result.metric_data
