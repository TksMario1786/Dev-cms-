from typing import List, Optional, Protocol

from app.activity.domain.entities import ActivityAggregates, ActivityEvent


class ActivityRepository(Protocol):
    def add(self, event: ActivityEvent) -> ActivityEvent: ...

    def list_newest_first(self, limit: Optional[int] = None) -> List[ActivityEvent]: ...

    def get_aggregates(self, top_pages_limit: int, event_counts_limit: int) -> ActivityAggregates: ...


class ContentStats(Protocol):
    def count_posts(self, status: Optional[str] = None) -> int: ...
