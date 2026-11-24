from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.activity.domain.entities import ActivityAggregates, ActivityEvent, NAVIGATION_EVENTS
from app.activity.infrastructure.orm import ActivityLogModel


def _to_entity(row: ActivityLogModel) -> ActivityEvent:
    return ActivityEvent(
        id=row.id,
        event_name=row.event_name,
        target=row.target,
        meta=row.meta if isinstance(row.meta, dict) else {},
        created_at=row.created_at,
    )


class SqlAlchemyActivityRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, event: ActivityEvent) -> ActivityEvent:
        row = ActivityLogModel(
            event_name=event.event_name,
            target=event.target,
            meta=dict(event.meta),
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _to_entity(row)

    def list_newest_first(self, limit: Optional[int] = None) -> List[ActivityEvent]:
        query = self._session.query(ActivityLogModel).order_by(ActivityLogModel.id.desc())
        if limit is not None:
            query = query.limit(limit)
        rows = query.all()
        return [_to_entity(row) for row in rows]

    def get_aggregates(self, top_pages_limit: int, event_counts_limit: int) -> ActivityAggregates:
        event_label = func.coalesce(func.nullif(ActivityLogModel.event_name, ""), "unknown")
        route = func.coalesce(func.nullif(func.trim(ActivityLogModel.target), ""), "/")
        event_count = func.count(ActivityLogModel.id)

        total_activities = self._session.query(event_count).scalar() or 0
        navigation_views = (
            self._session.query(event_count)
            .filter(ActivityLogModel.event_name.in_(NAVIGATION_EVENTS))
            .scalar()
            or 0
        )
        top_pages = (
            self._session.query(route, event_count)
            .filter(ActivityLogModel.event_name.in_(NAVIGATION_EVENTS))
            .group_by(route)
            .order_by(event_count.desc(), func.max(ActivityLogModel.id).desc())
            .limit(top_pages_limit)
            .all()
        )
        event_counts = (
            self._session.query(event_label, event_count)
            .group_by(event_label)
            .order_by(event_count.desc(), func.max(ActivityLogModel.id).desc())
            .limit(event_counts_limit)
            .all()
        )
        return ActivityAggregates(
            total_activities=total_activities,
            navigation_views=navigation_views,
            top_pages=[(name, count) for name, count in top_pages],
            event_counts=[(name, count) for name, count in event_counts],
        )
