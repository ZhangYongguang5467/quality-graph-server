"""Tests for CollectionService orchestration logic."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.collection_service import CollectionService, CollectionSummary

# --- Helpers ---

def _make_project(
    project_id: str = "proj-1",
    status: str = "active",
    current_stage: str = "dev_test",
) -> MagicMock:
    p = MagicMock()
    p.id = project_id
    p.status = status
    p.current_stage = current_stage
    return p


def _make_rule(rule_code: str, data_source: str, stage_name: str = "dev_test") -> MagicMock:
    r = MagicMock()
    r.rule_code = rule_code
    r.data_source = data_source
    r.stage_name = stage_name
    return r


def _make_collector(source_system: str) -> MagicMock:
    c = MagicMock()
    c.source_system = source_system
    c.execute = AsyncMock()
    return c


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.commit = AsyncMock()
    session.execute = AsyncMock()
    return session


# --- TestBuildCollectorMap ---


class TestBuildCollectorMap:
    """Verify collector_map indexes by source_system."""

    @patch("app.services.collection_service.StageStrategyManager")
    def test_builds_map_keyed_by_source_system(
        self, mock_manager_cls: MagicMock, mock_session: AsyncMock
    ) -> None:
        gitlab = _make_collector("gitlab")
        sonar = _make_collector("sonarqube")
        mock_manager_cls.return_value.load_collectors.return_value = [gitlab, sonar]

        service = CollectionService(mock_session)
        cmap = service._build_collector_map()

        assert set(cmap.keys()) == {"gitlab", "sonarqube"}
        assert cmap["gitlab"] is gitlab
        assert cmap["sonarqube"] is sonar

    @patch("app.services.collection_service.StageStrategyManager")
    def test_caches_collector_map(
        self, mock_manager_cls: MagicMock, mock_session: AsyncMock
    ) -> None:
        mock_manager_cls.return_value.load_collectors.return_value = [_make_collector("gitlab")]

        service = CollectionService(mock_session)
        map1 = service._build_collector_map()
        map2 = service._build_collector_map()

        assert map1 is map2
        mock_manager_cls.return_value.load_collectors.assert_called_once()


# --- TestCollectProject ---


class TestCollectProject:
    """Test collect_project orchestration."""

    @pytest.mark.asyncio
    async def test_project_not_found_returns_skipped(self, mock_session: AsyncMock) -> None:
        service = CollectionService(mock_session)
        service.project_repo = MagicMock()
        service.project_repo.get_by_id = AsyncMock(return_value=None)

        summary = await service.collect_project("missing-id")

        assert summary.project_id == "missing-id"
        assert summary.skipped == 1
        assert summary.stage_name == ""

    @pytest.mark.asyncio
    async def test_inactive_project_returns_skipped(self, mock_session: AsyncMock) -> None:
        project = _make_project(status="inactive")
        service = CollectionService(mock_session)
        service.project_repo = MagicMock()
        service.project_repo.get_by_id = AsyncMock(return_value=project)

        summary = await service.collect_project("proj-1")

        assert summary.skipped == 1
        assert summary.stage_name == "dev_test"

    @pytest.mark.asyncio
    @patch("app.services.collection_service.StageStrategyManager")
    async def test_stage_filtered_rules_collected(
        self, mock_manager_cls: MagicMock, mock_session: AsyncMock
    ) -> None:
        project = _make_project(current_stage="dev_test")
        gitlab_collector = _make_collector("gitlab")
        mock_manager_cls.return_value.load_collectors.return_value = [gitlab_collector]

        rule1 = _make_rule("R001", "gitlab", "dev_test")
        rule2 = _make_rule("R002", "gitlab", "dev_test")

        service = CollectionService(mock_session)
        service.project_repo = MagicMock()
        service.project_repo.get_by_id = AsyncMock(return_value=project)
        service.rule_repo = MagicMock()
        service.rule_repo.get_active_rules_by_source_and_stage = AsyncMock(
            return_value=[rule1, rule2]
        )

        summary = await service.collect_project("proj-1")

        assert summary.total == 2
        assert summary.succeeded == 2
        assert summary.failed == 0
        assert summary.stage_name == "dev_test"
        service.rule_repo.get_active_rules_by_source_and_stage.assert_called_once_with(
            "gitlab", "dev_test"
        )

    @pytest.mark.asyncio
    @patch("app.services.collection_service.StageStrategyManager")
    async def test_single_failure_does_not_block_others(
        self, mock_manager_cls: MagicMock, mock_session: AsyncMock
    ) -> None:
        project = _make_project()
        collector = _make_collector("gitlab")
        collector.execute = AsyncMock(
            side_effect=[RuntimeError("api timeout"), None]
        )
        mock_manager_cls.return_value.load_collectors.return_value = [collector]

        rule1 = _make_rule("R001", "gitlab")
        rule2 = _make_rule("R002", "gitlab")

        service = CollectionService(mock_session)
        service.project_repo = MagicMock()
        service.project_repo.get_by_id = AsyncMock(return_value=project)
        service.rule_repo = MagicMock()
        service.rule_repo.get_active_rules_by_source_and_stage = AsyncMock(
            return_value=[rule1, rule2]
        )

        summary = await service.collect_project("proj-1")

        assert summary.succeeded == 1
        assert summary.failed == 1
        assert len(summary.errors) == 1
        assert summary.errors[0]["rule_code"] == "R001"

    @pytest.mark.asyncio
    @patch("app.services.collection_service.StageStrategyManager")
    async def test_no_collector_for_source_skips_rule(
        self, mock_manager_cls: MagicMock, mock_session: AsyncMock
    ) -> None:
        """Rule with data_source not in collector_map gets skipped."""
        project = _make_project()
        mock_manager_cls.return_value.load_collectors.return_value = [
            _make_collector("gitlab")
        ]
        # Rule references "sonarqube" but only gitlab collector loaded
        rule = _make_rule("R010", "sonarqube")

        service = CollectionService(mock_session)
        service.project_repo = MagicMock()
        service.project_repo.get_by_id = AsyncMock(return_value=project)
        service.rule_repo = MagicMock()
        service.rule_repo.get_active_rules_by_source_and_stage = AsyncMock(
            side_effect=lambda src, stg: [rule] if src == "gitlab" else []
        )

        summary = await service.collect_project("proj-1")

        # The rule's data_source is "sonarqube" but collector_map only has "gitlab"
        assert summary.skipped == 1
        assert summary.succeeded == 0


# --- TestCollectAll ---


class TestCollectAll:
    """Test collect_all fan-out across multiple projects."""

    @pytest.mark.asyncio
    @patch("app.services.collection_service.StageStrategyManager")
    async def test_collect_all_fans_out(
        self, mock_manager_cls: MagicMock, mock_session: AsyncMock
    ) -> None:
        mock_manager_cls.return_value.load_collectors.return_value = []

        p1 = _make_project("proj-1")
        p2 = _make_project("proj-2")

        # Mock session.execute for the select query in collect_all
        scalars_mock = MagicMock()
        scalars_mock.all.return_value = [p1, p2]
        result_mock = MagicMock()
        result_mock.scalars.return_value = scalars_mock
        mock_session.execute = AsyncMock(return_value=result_mock)

        service = CollectionService(mock_session)
        service.project_repo = MagicMock()
        service.project_repo.get_by_id = AsyncMock(side_effect=[p1, p2])
        service.rule_repo = MagicMock()
        service.rule_repo.get_active_rules_by_source_and_stage = AsyncMock(
            return_value=[]
        )

        result = await service.collect_all()

        assert result["project_count"] == 2
        assert len(result["summaries"]) == 2


# --- TestCollectionSummary ---


class TestCollectionSummary:
    """Test CollectionSummary dataclass."""

    def test_to_dict(self) -> None:
        summary = CollectionSummary(
            project_id="proj-1",
            stage_name="dev_test",
            total=5,
            succeeded=3,
            failed=1,
            skipped=1,
            errors=[{"rule_code": "R001", "error": "timeout"}],
        )
        d = summary.to_dict()
        assert d["project_id"] == "proj-1"
        assert d["total"] == 5
        assert d["succeeded"] == 3
        assert d["failed"] == 1
        assert d["skipped"] == 1
        assert len(d["errors"]) == 1
