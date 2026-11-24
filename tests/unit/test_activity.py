import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.activity.application.use_cases import GetMetrics, RecordActivity
from app.activity.domain.entities import ActivityEvent
from app.activity.infrastructure.repository_content_stats import RepositoryContentStats
from app.activity.infrastructure.orm import ActivityLogModel
from app.activity.infrastructure.sqlalchemy_activity_repository import SqlAlchemyActivityRepository
from app.posts.domain.entities import Post, PostStatus
from app.shared.infrastructure.database import Base
from tests.fakes import InMemoryActivityRepository, InMemoryPostRepository


class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryActivityRepository()
        posts = InMemoryPostRepository([
            Post(title=str(i), status=status, category="c", author="a", excerpt="e", content="c")
            for i, status in enumerate([PostStatus.PUBLISHED, PostStatus.PUBLISHED, PostStatus.DRAFT])
        ])
        self.metrics = GetMetrics(self.repository, RepositoryContentStats(posts))

    def test_record_returns_stored_event(self):
        event = RecordActivity(self.repository).execute(ActivityEvent(target="/blog"))
        self.assertEqual((event.id, event.event_name, event.target), (1, "navigation_view", "/blog"))

    def test_metrics_report(self):
        record = RecordActivity(self.repository)
        for target in ["/blog", "/blog", "  ", "/"]:
            record.execute(ActivityEvent(target=target))
        record.execute(ActivityEvent(event_name="open_post", target="/blog/1"))

        report = self.metrics.execute()
        self.assertEqual((report.total_posts, report.published_posts, report.draft_posts), (3, 2, 1))
        self.assertEqual((report.total_activities, report.navigation_views), (5, 5))
        self.assertEqual(report.top_pages, [("/", 2), ("/blog", 2), ("/blog/1", 1)])
        self.assertEqual(report.event_counts[0], ("navigation_view", 4))
        self.assertEqual([event.id for event in report.recent_activity], [5, 4, 3, 2, 1])

    def test_sql_repository_aggregates_and_limits_in_database(self):
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(bind=engine, tables=[ActivityLogModel.__table__])
        try:
            with Session(engine) as session:
                session.add_all(
                    [
                        ActivityLogModel(event_name="navigation_view", target="/blog"),
                        ActivityLogModel(event_name="navigation_view", target=" /blog "),
                        ActivityLogModel(event_name="open_post", target="  "),
                        ActivityLogModel(event_name="update_post", target="/admin"),
                    ]
                )
                session.commit()
                repository = SqlAlchemyActivityRepository(session)

                aggregates = repository.get_aggregates(top_pages_limit=1, event_counts_limit=2)
                self.assertEqual(aggregates.total_activities, 4)
                self.assertEqual(aggregates.navigation_views, 3)
                self.assertEqual(aggregates.top_pages, [("/blog", 2)])
                self.assertEqual(aggregates.event_counts, [("navigation_view", 2), ("update_post", 1)])
                self.assertEqual(len(repository.list_newest_first(limit=2)), 2)
        finally:
            Base.metadata.drop_all(bind=engine, tables=[ActivityLogModel.__table__])
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
