"""Tests for GitLabCollector."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode
from app.services.strategies.collectors.gitlab_collector import GitLabCollector


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def collector(mock_session: AsyncMock) -> GitLabCollector:
    with patch.object(GitLabCollector, "__init__", lambda self, s: None):
        c = GitLabCollector(mock_session)
    c.session = mock_session
    c.metric_record_repo = MagicMock()
    c.metric_record_repo.create = AsyncMock()
    c.gitlab_url = "https://gitlab.example.com"
    c.gitlab_token = "test-token"
    c.project_repo = AsyncMock()
    c.source_system = "gitlab"
    c.collect_type = "api"
    return c


def _make_project(gitlab_project_id: str | None = "123") -> MagicMock:
    project = MagicMock()
    project.gitlab_project_id = gitlab_project_id
    project.current_stage = "dev_test"
    return project


class TestCollectErrors:
    """Test collect() error paths."""

    @pytest.mark.asyncio
    async def test_project_not_found(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=None)
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("missing-id", "dev_test", "gitlab_mr_merge_rate")
        assert exc_info.value.error_code == ErrorCode.RESOURCE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_gitlab_project_id_missing(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project(None))
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "gitlab_mr_merge_rate")
        assert exc_info.value.error_code == ErrorCode.GITLAB_PROJECT_NOT_CONFIGURED

    @pytest.mark.asyncio
    async def test_unknown_rule_code(self, collector: GitLabCollector) -> None:
        with pytest.raises(CollectorError) as exc_info:
            await collector.collect("proj-1", "dev_test", "unknown_rule")
        assert exc_info.value.error_code == ErrorCode.COLLECT_FAILED


class TestMrMergeRate:
    """Test _collect_mr_merge_rate handler."""

    @pytest.mark.asyncio
    async def test_computes_correct_rate(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        mrs = [
            {"iid": 1, "state": "merged"},
            {"iid": 2, "state": "merged"},
            {"iid": 3, "state": "opened"},
            {"iid": 4, "state": "closed"},
        ]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = mrs
        resp.headers = {"x-total-pages": "1"}

        with patch("app.services.strategies.collectors.gitlab_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "gitlab_mr_merge_rate")

        assert result["total"] == 4
        assert result["merged"] == 2
        assert result["rate"] == 50.0


class TestMrReviewCoverage:
    """Test _collect_mr_review_coverage handler."""

    @pytest.mark.asyncio
    async def test_computes_correct_rate(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        mrs = [
            {"iid": 1, "state": "merged"},
            {"iid": 2, "state": "merged"},
            {"iid": 3, "state": "opened"},
        ]
        approvals_with = {"approved_by": [{"user": {"id": 10}}]}
        approvals_without = {"approved_by": []}

        mr_resp = MagicMock(spec=httpx.Response)
        mr_resp.json.return_value = mrs
        mr_resp.headers = {"x-total-pages": "1"}

        approval_resp_1 = MagicMock(spec=httpx.Response)
        approval_resp_1.json.return_value = approvals_with
        approval_resp_2 = MagicMock(spec=httpx.Response)
        approval_resp_2.json.return_value = approvals_with
        approval_resp_3 = MagicMock(spec=httpx.Response)
        approval_resp_3.json.return_value = approvals_without

        with patch("app.services.strategies.collectors.gitlab_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(
                side_effect=[mr_resp, approval_resp_1, approval_resp_2, approval_resp_3]
            )
            result = await collector.collect("proj-1", "dev_test", "gitlab_mr_review_coverage")

        assert result["total"] == 3
        assert result["reviewed"] == 2
        assert result["rate"] == 66.67

    @pytest.mark.asyncio
    async def test_zero_mrs(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = []
        resp.headers = {"x-total-pages": "1"}

        with patch("app.services.strategies.collectors.gitlab_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "gitlab_mr_review_coverage")

        assert result["total"] == 0
        assert result["reviewed"] == 0
        assert result["rate"] == 0.0


class TestPipelineSuccessRate:
    """Test _collect_pipeline_success_rate handler."""

    @pytest.mark.asyncio
    async def test_computes_correct_rate(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        pipelines = [
            {"id": 1, "status": "success"},
            {"id": 2, "status": "success"},
            {"id": 3, "status": "failed"},
        ]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = pipelines
        resp.headers = {"x-total-pages": "1"}

        with patch("app.services.strategies.collectors.gitlab_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "gitlab_pipeline_success_rate")

        assert result["total"] == 3
        assert result["success"] == 2
        assert result["rate"] == 66.67


class TestCommitFrequency:
    """Test _collect_commit_frequency handler."""

    @pytest.mark.asyncio
    async def test_computes_correct_frequency(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        commits = [{"id": f"sha{i}"} for i in range(60)]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = commits
        resp.headers = {"x-total-pages": "1"}

        with patch("app.services.strategies.collectors.gitlab_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            result = await collector.collect("proj-1", "dev_test", "gitlab_commit_frequency")

        assert result["total"] == 60
        assert result["frequency"] == 2.0


class TestTransform:
    """Test transform() strips _rule_code and returns clean data."""

    def test_strips_rule_code_key(self, collector: GitLabCollector) -> None:
        raw = {"total": 10, "merged": 5, "rate": 50.0, "_rule_code": "gitlab_mr_merge_rate"}
        result = collector.transform(raw)
        assert "_rule_code" not in result
        assert result == {"total": 10, "merged": 5, "rate": 50.0}

    def test_transform_pipeline(self, collector: GitLabCollector) -> None:
        raw = {"total": 3, "success": 2, "rate": 66.67, "_rule_code": "gitlab_pipeline_success_rate"}
        result = collector.transform(raw)
        assert result == {"total": 3, "success": 2, "rate": 66.67}

    def test_transform_commit_frequency(self, collector: GitLabCollector) -> None:
        raw = {"total": 60, "frequency": 2.0, "_rule_code": "gitlab_commit_frequency"}
        result = collector.transform(raw)
        assert result == {"total": 60, "frequency": 2.0}


class TestPagination:
    """Test _gitlab_get_paginated handles multi-page responses."""

    @pytest.mark.asyncio
    async def test_multi_page(self, collector: GitLabCollector) -> None:
        page1_resp = MagicMock(spec=httpx.Response)
        page1_resp.json.return_value = [{"id": 1}, {"id": 2}]
        page1_resp.headers = {"x-total-pages": "2"}

        page2_resp = MagicMock(spec=httpx.Response)
        page2_resp.json.return_value = [{"id": 3}]
        page2_resp.headers = {"x-total-pages": "2"}

        with patch("app.services.strategies.collectors.gitlab_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(side_effect=[page1_resp, page2_resp])
            result = await collector._gitlab_get_paginated("/projects/123/pipelines")

        assert len(result) == 3
        assert result == [{"id": 1}, {"id": 2}, {"id": 3}]


class TestExecuteFlow:
    """Test full execute() flow with mocked HTTP and session."""

    @pytest.mark.asyncio
    async def test_full_execute(self, collector: GitLabCollector) -> None:
        collector.project_repo.get_by_id = AsyncMock(return_value=_make_project())
        mrs = [
            {"iid": 1, "state": "merged"},
            {"iid": 2, "state": "opened"},
        ]
        resp = MagicMock(spec=httpx.Response)
        resp.json.return_value = mrs
        resp.headers = {"x-total-pages": "1"}

        with patch("app.services.strategies.collectors.gitlab_collector.http_client") as mock_http:
            mock_http.request = AsyncMock(return_value=resp)
            results = await collector.execute("proj-1", "dev_test", "gitlab_mr_merge_rate")

        assert len(results) == 1
        result = results[0]
        assert result.rule_code == "gitlab_mr_merge_rate"
        assert result.source_system == "gitlab"
        assert result.is_valid is True
        assert result.metric_data["rate"] == 50.0
        assert "_rule_code" not in result.metric_data
