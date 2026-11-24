from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.activity.domain.entities import ActivityAggregates, ActivityEvent, NAVIGATION_EVENTS
from app.contact.domain.entities import ContactMessage
from app.posts.domain.entities import Post, PostStatus


def _now() -> datetime:
    return datetime(2026, 1, 1, tzinfo=timezone.utc)


class InMemoryPostRepository:
    def __init__(self, posts: Optional[List[Post]] = None):
        self.items: Dict[int, Post] = {}
        for post in posts or []:
            self.add(post)

    def list(self, status: Optional[PostStatus] = None) -> List[Post]:
        rows = [replace(post) for post in self.items.values() if status is None or post.status is status]
        return sorted(rows, key=lambda post: post.id, reverse=True)

    def get(self, post_id: int) -> Optional[Post]:
        post = self.items.get(post_id)
        return replace(post) if post else None

    def add(self, post: Post) -> Post:
        stored = replace(post, id=len(self.items) + 1, created_at=_now())
        self.items[stored.id] = stored
        return replace(stored)

    def update(self, post: Post) -> Post:
        self.items[post.id] = replace(post)
        return replace(post)

    def delete(self, post_id: int) -> None:
        self.items.pop(post_id, None)

    def count(self, status: Optional[PostStatus] = None) -> int:
        return len(self.list(status))


class InMemoryActivityRepository:
    def __init__(self):
        self.items: List[ActivityEvent] = []

    def add(self, event: ActivityEvent) -> ActivityEvent:
        stored = replace(event, id=len(self.items) + 1, created_at=_now())
        self.items.append(stored)
        return stored

    def list_newest_first(self, limit: Optional[int] = None) -> List[ActivityEvent]:
        events = sorted(self.items, key=lambda event: event.id, reverse=True)
        return events[:limit] if limit is not None else events

    def get_aggregates(self, top_pages_limit: int, event_counts_limit: int) -> ActivityAggregates:
        events = self.list_newest_first()
        navigation = [event for event in events if event.event_name in NAVIGATION_EVENTS]
        page_counts = Counter(event.route for event in navigation)
        event_counts = Counter(event.event_name or "unknown" for event in events)
        return ActivityAggregates(
            total_activities=len(events),
            navigation_views=len(navigation),
            top_pages=page_counts.most_common(top_pages_limit),
            event_counts=event_counts.most_common(event_counts_limit),
        )


class InMemoryContactMessageRepository:
    def __init__(self):
        self.items: Dict[int, ContactMessage] = {}

    def add(self, message: ContactMessage) -> ContactMessage:
        stored = replace(message, id=len(self.items) + 1, created_at=_now())
        self.items[stored.id] = stored
        return replace(stored)

    def list(self, status: Optional[str] = None) -> List[ContactMessage]:
        messages = [
            replace(message)
            for message in self.items.values()
            if status is None or message.status == status
        ]
        return sorted(messages, key=lambda message: message.id, reverse=True)

    def get(self, message_id: int) -> Optional[ContactMessage]:
        message = self.items.get(message_id)
        return replace(message) if message else None

    def update(self, message: ContactMessage) -> ContactMessage:
        self.items[message.id] = replace(message)
        return replace(message)

    def delete(self, message_id: int) -> None:
        self.items.pop(message_id, None)


class InMemoryLandingRepository:
    def __init__(self, stored=None):
        self.stored = stored

    def get(self):
        return self.stored

    def save(self, values) -> None:
        self.stored = values
