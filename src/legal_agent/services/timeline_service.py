"""Timeline management service. Milestone 3 implementation."""

from sqlalchemy.orm import Session

from legal_agent.core.models import TimelineEvent
from legal_agent.core.schemas import CreateTimelineEventRequest


class TimelineService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add_event(self, request: CreateTimelineEventRequest) -> TimelineEvent:
        """Add a dated event to a case timeline."""
        raise NotImplementedError("TimelineService.add_event — Milestone 3")

    def get_timeline(self, case_id: int) -> list[TimelineEvent]:
        """Return all events for a case, sorted by event_date ascending."""
        raise NotImplementedError("TimelineService.get_timeline — Milestone 3")
