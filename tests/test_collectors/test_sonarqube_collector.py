"""Tests for SonarQubeCollector."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode
from app.services.strategies.collectors.sonarqube_collector import SonarQubeCollector


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def collector(mock_session: AsyncMock) -> SonarQubeCollector:
    with patch.object(SonarQubeCollector, "__init__", lambda self, s: None):
        c = SonarQubeCollector(mock_session)
    c.session = mock_session
    c.metric_record_repo = MagicMock()
    c.metric_record_repo.create = AsyncMock()
    c.sonarqube_url = "https://sonarqube.example.com"
    c.sonarqube_token = "test-token"
    c.project_repo = AsyncMock()
    c.source_system = "sonarqube"
    c.collect_type = "api"
    return c


def _make_project(sonarqube_project_key: str | None = "my-project") -> MagicMock:
    project = MagicMock()
    project.sonarqube_project_key = sonarqube_project_key
    project.current_stage = "dev_test"
    return project


class TestCollectErrors:
    """Test collect() error paths."""

    @pytest.mark.asyncio
    async def test_project_not_found(self, collector: SonarQubeCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=None)
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("missing-id", "dev_test", "sonarqube_measures")
        assert exc_info.value.error_code == ErrorCode.RESOURCE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_sonarqube_project_key_missing(self, collector: SonarQubeCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project(None))
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "sonarqube_measures")
        assert exc_info.value.error_code == ErrorCode.SONARQUBE_PROJECT_NOT_CONFIGURED

    @pytest.mark.asyncio
    async def test_unknown_rule_code(self, collector: SonarQubeCollector) -> None:
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "unknown_rule")
        assert exc_info.value.error_code == ErrorCode.COLLECT_FAILED


class TestMeasures:
    """Test _collect_measures handler."""

    @pytest.mark.asyncio
    async def test_returns_correct_metrics(self, collector: SonarQubeCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        api_response = {
            "component": {
                "measures": [
                    {"metric": "bugs", "value": "3"},
                    {"metric": "coverage", "value": "82.5"},
                    {"metric": "ncloc", "value": "12000"},
                ]
            }
        }
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = api_response

        with patch("app.services.strategies.collectors.sonarqube_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "sonarqube_measures")

        assert result["bugs"] == "3"
        assert result["coverage"] == "82.5"
        assert result["ncloc"] == "12000"
        assert result["_rule_code"] == "sonarqube_measures"


class TestQualityGate:
    """Test _collect_quality_gate handler."""

    @pytest.mark.asyncio
    async def test_returns_correct_status(self, collector: SonarQubeCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        api_response = {
            "projectStatus": {
                "status": "OK",
                "conditions": [
                    {"status": "OK", "metricKey": "coverage", "comparator": "LT", "errorThreshold": "80"},
                    {"status": "OK", "metricKey": "bugs", "comparator": "GT", "errorThreshold": "0"},
                ],
            }
        }
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = api_response

        with patch("app.services.strategies.collectors.sonarqube_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "sonarqube_quality_gate")

        assert result["status"] == "OK"
        assert len(result["conditions"]) == 2
        assert result["_rule_code"] == "sonarqube_quality_gate"


class TestScanHistory:
    """Test _collect_scan_history handler."""

    @pytest.mark.asyncio
    async def test_returns_correct_history(self, collector: SonarQubeCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        api_response = {
            "analyses": [
                {"key": "a1", "date": "2026-02-20T10:00:00+0000", "events": []},
                {"key": "a2", "date": "2026-02-19T10:00:00+0000", "events": [{"name": "Quality Gate"}]},
            ]
        }
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = api_response

        with patch("app.services.strategies.collectors.sonarqube_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "sonarqube_scan_history")

        assert result["total"] == 2
        assert len(result["analyses"]) == 2
        assert result["_rule_code"] == "sonarqube_scan_history"


class TestTransform:
    """Test transform() strips _rule_code and returns clean data."""

    def test_strips_rule_code_measures(self, collector: SonarQubeCollector) -> None:
        raw = {"bugs": "3", "coverage": "82.5", "_rule_code": "sonarqube_measures"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"bugs": "3", "coverage": "82.5"}

    def test_strips_rule_code_quality_gate(self, collector: SonarQubeCollector) -> None:
        raw = {"status": "OK", "conditions": [], "_rule_code": "sonarqube_quality_gate"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"status": "OK", "conditions": []}

    def test_strips_rule_code_scan_history(self, collector: SonarQubeCollector) -> None:
        raw = {"analyses": [], "total": 0, "_rule_code": "sonarqube_scan_history"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"analyses": [], "total": 0}


class TestExecuteFlow:
    """Test full execute() flow with mocked HTTP and session."""

    @pytest.mark.asyncio
    async def test_full_execute(self, collector: SonarQubeCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        api_response = {
            "component": {
                "measures": [
                    {"metric": "bugs", "value": "0"},
                    {"metric": "coverage", "value": "90.0"},
                ]
            }
        }
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = api_response

        with patch("app.services.strategies.collectors.sonarqube_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            results = await collector.execute("proj-1", "dev_test", "sonarqube_measures")

        assert len(results) == 1
        result = results[0]
        assert result.rule_code == "sonarqube_measures"
        assert result.source_system == "sonarqube"
        assert result.is_valid is True
        assert result.metric_data["bugs"] == "0"
        assert result.metric_data["coverage"] == "90.0"
        assert "_rule_code" not in result.metric_data
