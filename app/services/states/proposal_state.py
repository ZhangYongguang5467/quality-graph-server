"""Proposal stage state implementation."""

from app.enums.project_stage import ProjectStage
from app.services.states.abstract_state import AbstractState


class ProposalState(AbstractState):
    """State handler for the PROPOSAL stage."""

    def check_event_sequence(self, current_stage: ProjectStage, event: str) -> None:
        raise NotImplementedError
