from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class PostStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


class Platform(str, Enum):
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TIKTOK = "tiktok"
    LINKEDIN = "linkedin"


@dataclass
class Post:
    id: int
    topic: str
    platform: str
    content: str
    status: PostStatus
    brand_name: str
    created_at: datetime
    scheduled_at: Optional[datetime] = None
    published_at: Optional[datetime] = None

    def short_content(self, chars: int = 80) -> str:
        first_line = self.content.strip().splitlines()[0]
        return first_line[:chars] + "..." if len(first_line) > chars else first_line

    def scheduled_date_str(self) -> str:
        if self.scheduled_at:
            return self.scheduled_at.strftime("%Y-%m-%d %H:%M")
        return "—"
