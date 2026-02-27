"""Tests for Celery task configuration and task functions."""

from unittest.mock import patch

import pytest

from app.tasks.celery_app import celery_app
from app.tasks.collect_tasks import collect_all_metrics, collect_project_metrics
from app.tasks.push_tasks import push_notification


class TestCeleryConfig:
    """Test Celery app configuration."""

    def test_broker_configured(self) -> None:
        assert celery_app.conf.broker_url is not None

    def test_serialization_is_json(self) -> None:
        assert celery_app.conf.task_serializer == "json"
        assert celery_app.conf.result_serializer == "json"

    def test_timezone_is_utc(self) -> None:
        assert celery_app.conf.timezone == "UTC"
        assert celery_app.conf.enable_utc is True

    def test_task_acks_late(self) -> None:
        assert celery_app.conf.task_acks_late is True

    def test_beat_schedule_has_collect_task(self) -> None:
        schedule = celery_app.conf.beat_schedule
        assert "collect-metrics-hourly" in schedule
        entry = schedule["collect-metrics-hourly"]
        assert entry["task"] == "app.tasks.collect_tasks.collect_all_metrics"


class TestCollectTasks:
    """Test metrics collection tasks."""

    def test_collect_all_metrics_returns_dispatched(self) -> None:
        with patch(
            "app.tasks.collect_tasks._collect_all_async",
            return_value={"status": "dispatched", "project_count": "0"},
        ):
            result = collect_all_metrics()
        assert result["status"] == "dispatched"

    def test_collect_project_metrics_returns_completed(self) -> None:
        with patch(
            "app.tasks.collect_tasks._collect_project_async",
            return_value={
                "status": "completed",
                "project_id": "proj-1",
                "stage_name": "dev_test",
                "total": "2",
                "succeeded": "2",
                "failed": "0",
                "skipped": "0",
            },
        ):
            result = collect_project_metrics("proj-1")
        assert result["status"] == "completed"
        assert result["project_id"] == "proj-1"
        assert result["succeeded"] == "2"

    def test_collect_project_metrics_retries_on_error(self) -> None:
        with (
            patch.object(
                collect_project_metrics, "retry", side_effect=Exception("retry"),
            ) as mock_retry,
            patch("app.tasks.collect_tasks._collect_project_async", side_effect=RuntimeError("fail")),
            pytest.raises(Exception, match="retry"),
        ):
            collect_project_metrics("proj-1")
        mock_retry.assert_called_once()


class TestPushTasks:
    """Test push notification tasks."""

    def test_push_notification_returns_sent(self) -> None:
        result = push_notification("proj-1", {"message": "test"})
        assert result["status"] == "sent"
        assert result["project_id"] == "proj-1"

    def test_push_notification_retries_on_error(self) -> None:
        call_count = 0

        def info_side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise RuntimeError("fail")

        with (
            patch.object(
                push_notification, "retry", side_effect=Exception("retry"),
            ) as mock_retry,
            patch("app.tasks.push_tasks.logger") as mock_logger,
            pytest.raises(Exception, match="retry"),
        ):
            mock_logger.info.side_effect = info_side_effect
            push_notification("proj-1", {"message": "test"})
        mock_retry.assert_called_once()
