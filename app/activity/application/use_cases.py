from app.activity.domain.entities import ActivityEvent, MetricsReport
from app.activity.domain.ports import ActivityRepository, ContentStats

TOP_PAGES_LIMIT = 8
EVENT_COUNTS_LIMIT = 8
RECENT_ACTIVITY_LIMIT = 25


class RecordActivity:
    def __init__(self, repository: ActivityRepository):
        self._repository = repository

    def execute(self, event: ActivityEvent) -> ActivityEvent:
        return self._repository.add(event)

class GetMetrics:
    def __init__(self, repository: ActivityRepository, stats: ContentStats):
        self._repository = repository
        self._stats = stats

    def execute(self) -> MetricsReport:
        aggregates = self._repository.get_aggregates(TOP_PAGES_LIMIT, EVENT_COUNTS_LIMIT)
        events = self._repository.list_newest_first(limit=RECENT_ACTIVITY_LIMIT)
        return MetricsReport(
            total_posts=self._stats.count_posts(),
            published_posts=self._stats.count_posts("published"),
            draft_posts=self._stats.count_posts("draft"),
            total_activities=aggregates.total_activities,
            navigation_views=aggregates.navigation_views,
            top_pages=aggregates.top_pages,
            event_counts=aggregates.event_counts,
            recent_activity=events,
        )
