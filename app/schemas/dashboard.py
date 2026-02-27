"""Dashboard composite schemas (not ORM-backed)."""

from pydantic import BaseModel


class QCDScore(BaseModel):
    """Quality / Cost / Delivery score summary."""

    quality: float | None = None
    cost: float | None = None
    delivery: float | None = None


class StageSummary(BaseModel):
    """Per-stage metric and rule summary."""

    stage_name: str
    status: str
    metric_count: int
    rule_pass_count: int
    rule_total_count: int


class ProjectDashboard(BaseModel):
    """Aggregated project dashboard view."""

    project_id: str
    project_name: str
    current_stage: str
    stages: list[StageSummary]
    qcd_score: QCDScore | None = None
