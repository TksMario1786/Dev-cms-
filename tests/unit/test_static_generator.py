import asyncio
from datetime import datetime, timezone
from io import BytesIO
import unittest
from types import SimpleNamespace
from zipfile import ZipFile

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.landing.infrastructure.orm import CmsSettingModel
from app.shared.infrastructure.database import Base
from app.static_generator.api.router import (
    _blog_html,
    _post_html,
    _render_content,
    export_static_site,
    get_static_blog,
    get_static_landing,
    get_static_post,
)
from app.posts.infrastructure.orm import PostModel


class StaticGeneratorRenderingTests(unittest.TestCase):
    def test_blog_escapes_database_text_and_uses_relative_post_link(self):
        post = SimpleNamespace(
            id=7,
            title='<script>alert("x")</script>',
            category="Backend",
            author="Alice",
            created_at=None,
            excerpt="<b>excerpt</b>",
        )

        page = _blog_html([post])

        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", page)
        self.assertIn("&lt;b&gt;excerpt&lt;/b&gt;", page)
        self.assertIn('href="posts/post-7.html"', page)
        self.assertNotIn("<script>", page)

    def test_structured_blocks_escape_text_and_reject_unsafe_media_urls(self):
        rendered = _render_content(
            "",
            [
                {"type": "h2", "text": "<script>unsafe</script>"},
                {"type": "image", "url": "javascript:alert(1)", "alt": "bad"},
                {"type": "video", "url": "https://example.com/video"},
            ],
        )

        self.assertIn("&lt;script&gt;unsafe&lt;/script&gt;", rendered)
        self.assertNotIn("javascript:", rendered)
        self.assertIn('href="https://example.com/video"', rendered)

    def test_post_escapes_metadata_content_and_code(self):
        post = SimpleNamespace(
            title="<title>",
            category="News",
            author="A & B",
            created_at=None,
            excerpt="Summary",
            content="",
            blocks=[{"type": "code", "code": "<script>alert(1)</script>"}],
        )

        page = _post_html(post)

        self.assertIn("&lt;title&gt;", page)
        self.assertIn("A &amp; B", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertNotIn("<script>", page)

    def test_content_markers_are_formatted_and_escape_unsafe_urls(self):
        rendered = _render_content(
            "[imagen]: javascript:alert(1)\n[video]: https://example.com/watch",
            [],
        )

        self.assertNotIn("javascript:", rendered)
        self.assertIn('href="https://example.com/watch"', rendered)


class StaticGeneratorEndpointTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        self.session = sessionmaker(bind=engine)()
        self.addCleanup(engine.dispose)
        self.addCleanup(self.session.close)

    def add_post(self, title, *, status="published", created_at=None):
        post = PostModel(
            title=title,
            status=status,
            category="Backend",
            author="Alice",
            excerpt=f"Excerpt {title}",
            content=f"## {title}",
            blocks=[],
            created_at=created_at,
        )
        self.session.add(post)
        self.session.commit()
        return post

    def test_landing_uses_stored_config_and_escapes_values(self):
        self.session.add(
            CmsSettingModel(
                key="landing-page",
                value={
                    "heroTitle": "<h1>Alice</h1>",
                    "heroSubtitle": "Backend",
                    "profileImage": "data:image/png;base64,AAAA",
                    "skills": ["FastAPI"],
                    "projects": [
                        {
                            "title": "Project",
                            "description": "<script>bad</script>",
                            "technologies": ["Python"],
                            "githubUrl": "https://github.com/alice/project",
                        }
                    ],
                    "certificates": [{"name": "Certificate"}],
                },
            )
        )
        self.session.commit()

        response = get_static_landing(db=self.session)

        self.assertIn('src="data:image/png;base64,AAAA"', response.body.decode())
        self.assertIn("&lt;h1&gt;Alice&lt;/h1&gt;", response.body.decode())
        self.assertIn("&lt;script&gt;bad&lt;/script&gt;", response.body.decode())
        self.assertIn("https://github.com/alice/project", response.body.decode())
        self.assertIn("Certificate", response.body.decode())
        self.assertEqual(response.headers.get("content-disposition"), None)
        downloaded = get_static_landing(download=True, db=self.session)
        self.assertEqual(downloaded.headers["content-disposition"], 'attachment; filename="landing.html"')

    def test_blog_filters_published_posts_orders_by_date_and_sets_download(self):
        self.add_post("Older", created_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.add_post("Draft", status="draft", created_at=datetime(2026, 1, 3, tzinfo=timezone.utc))
        self.add_post("Newer", created_at=datetime(2026, 1, 2, tzinfo=timezone.utc))

        response = get_static_blog(db=self.session)
        content = response.body.decode()

        self.assertLess(content.index("Newer"), content.index("Older"))
        self.assertNotIn("Draft", content)
        self.assertIn('href="posts/post-3.html"', content)
        downloaded = get_static_blog(download=True, db=self.session)
        self.assertEqual(downloaded.headers["content-disposition"], 'attachment; filename="blog.html"')

    def test_post_lookup_returns_requested_html_or_spanish_404(self):
        post = self.add_post("Artículo")

        downloaded = get_static_post(post.id, download=True, db=self.session)

        self.assertIn("Artículo", downloaded.body.decode())
        self.assertEqual(
            downloaded.headers["content-disposition"],
            f'attachment; filename="post-{post.id}.html"',
        )
        with self.assertRaises(HTTPException) as ctx:
            get_static_post(999, db=self.session)
        self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (404, "Artículo no encontrado"))

    def test_export_zip_contains_static_landing_blog_and_only_published_posts(self):
        self.add_post("Published")
        self.add_post("Draft", status="draft")
        response = export_static_site(db=self.session)

        async def read_body():
            return b"".join([chunk async for chunk in response.body_iterator])

        archive_bytes = asyncio.run(read_body())
        with ZipFile(BytesIO(archive_bytes)) as archive:
            self.assertEqual(
                set(archive.namelist()),
                {"index.html", "blog.html", "posts/post-1.html"},
            )
            self.assertIn("Published", archive.read("posts/post-1.html").decode())
        self.assertEqual(response.media_type, "application/zip")
        self.assertEqual(
            response.headers["content-disposition"],
            'attachment; filename="devblog-static-site.zip"',
        )


if __name__ == "__main__":
    unittest.main()
