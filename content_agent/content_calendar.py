from datetime import datetime
from typing import Optional

import database as db
from agent import ContentResult
from brand_voice import BrandVoice, DEFAULT_BRAND_VOICE
from models import Post, PostStatus


class ContentCalendar:
    def __init__(self, brand_voice: Optional[BrandVoice] = None):
        db.init_db()
        self.brand_voice = brand_voice or DEFAULT_BRAND_VOICE

    def save_result(self, result: ContentResult) -> list[Post]:
        posts = []
        for pc in result.platforms:
            post = db.insert_post(
                topic=result.topic,
                platform=pc.platform,
                content=pc.content,
                brand_name=self.brand_voice.brand_name,
            )
            db.log_action("post", "created", f"Draft created for {pc.platform} — {result.topic}", entity_id=post.id)
            posts.append(post)
        return posts

    def schedule(self, post_id: int, when: datetime) -> Post:
        post = db.schedule_post(post_id, when)
        if not post:
            raise ValueError(f"Post {post_id} not found")
        db.log_action("post", "scheduled", f"Scheduled for {when.strftime('%Y-%m-%d %H:%M')}", entity_id=post_id)
        return post

    def mark_published(self, post_id: int) -> Post:
        post = db.update_status(post_id, PostStatus.PUBLISHED, published_at=datetime.now())
        if not post:
            raise ValueError(f"Post {post_id} not found")
        db.log_action("post", "published", "Marked as published", entity_id=post_id)
        return post

    def mark_failed(self, post_id: int) -> Post:
        post = db.update_status(post_id, PostStatus.FAILED)
        if not post:
            raise ValueError(f"Post {post_id} not found")
        db.log_action("post", "failed", "Marked as failed", entity_id=post_id)
        return post

    def delete(self, post_id: int) -> bool:
        ok = db.delete_post(post_id)
        if ok:
            db.log_action("post", "deleted", "Post deleted", entity_id=post_id)
        return ok

    def drafts(self, platform: Optional[str] = None) -> list[Post]:
        return db.list_posts(status=PostStatus.DRAFT, platform=platform)

    def scheduled(self, platform: Optional[str] = None) -> list[Post]:
        return db.list_posts(status=PostStatus.SCHEDULED, platform=platform)

    def all_posts(self, platform: Optional[str] = None) -> list[Post]:
        return db.list_posts(platform=platform)

    def month_view(self, year: int, month: int) -> dict[str, list[Post]]:
        return db.posts_by_month(year, month)
