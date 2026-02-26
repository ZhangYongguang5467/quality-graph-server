from enum import Enum


class ProjectStage(str, Enum):
    """Project lifecycle stages (6 stages)."""

    PROPOSAL = "proposal"
    DESIGN = "design"
    DEV_TEST = "dev_test"
    RELEASE = "release"
    MONITORING = "monitoring"
    CLOSING = "closing"
