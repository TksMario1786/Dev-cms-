from typing import Optional

from app.posts.domain.entities import PostStatus
from app.posts.domain.ports import PostRepository


class RepositoryContentStats:
    def __init__(self, posts: PostRepository):
        self._posts = posts

    def count_posts(self, status: Optional[str] = None) -> int:
        return self._posts.count(PostStatus(status) if status else None)
