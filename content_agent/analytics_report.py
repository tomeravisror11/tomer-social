from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class PostMetrics:
    id: int
    post_id: int
    platform: str
    topic: str
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    clicks: int = 0
    recorded_at: datetime = field(default_factory=datetime.now)

    def engagement_rate(self) -> float:
        """(likes + comments + shares + saves) / views * 100"""
        if self.views == 0:
            return 0.0
        return round((self.likes + self.comments + self.shares + self.saves) / self.views * 100, 2)

    def total_engagement(self) -> int:
        return self.likes + self.comments + self.shares + self.saves


@dataclass
class PlatformSummary:
    platform: str
    post_count: int
    total_views: int
    total_likes: int
    total_comments: int
    total_shares: int
    total_saves: int
    total_clicks: int
    avg_engagement_rate: float

    def bar(self, max_val: int, width: int = 30) -> str:
        filled = int(self.total_views / max_val * width) if max_val else 0
        return "█" * filled + "░" * (width - filled)


@dataclass
class AnalyticsReport:
    period_label: str
    total_posts_tracked: int
    platform_summaries: list[PlatformSummary]
    top_posts: list[PostMetrics]
    ai_insights: str
    generated_at: datetime = field(default_factory=datetime.now)

    def print(self):
        w = 64
        icons = {"instagram": "📸", "facebook": "📘", "tiktok": "🎵", "linkedin": "💼"}

        print(f"\n{'='*w}")
        print(f"  ANALYTICS REPORT — {self.period_label}")
        print(f"  Generated : {self.generated_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"  Posts tracked: {self.total_posts_tracked}")
        print(f"{'='*w}")

        if self.platform_summaries:
            print(f"\n  PLATFORM OVERVIEW")
            print(f"  {'─'*w}")
            max_views = max((s.total_views for s in self.platform_summaries), default=1) or 1
            print(f"  {'PLATFORM':<12} {'POSTS':<7} {'VIEWS':<9} {'ENG%':<8} VIEWS BAR")
            print(f"  {'─'*60}")
            for s in self.platform_summaries:
                icon = icons.get(s.platform, "🌐")
                bar = s.bar(max_views)
                print(
                    f"  {icon} {s.platform:<10} {s.post_count:<7} {s.total_views:<9,} "
                    f"{s.avg_engagement_rate:<8.2f} {bar}"
                )

        if self.top_posts:
            print(f"\n{'─'*w}")
            print(f"  TOP {len(self.top_posts)} POSTS (by engagement)")
            print(f"  {'─'*w}")
            for i, p in enumerate(self.top_posts, 1):
                icon = icons.get(p.platform, "🌐")
                print(
                    f"  {i}. #{p.post_id} {icon} {p.platform:<10} "
                    f"views:{p.views:<7,} eng:{p.engagement_rate():.1f}%  {p.topic[:40]}"
                )
                print(
                    f"     👍{p.likes}  💬{p.comments}  🔁{p.shares}  🔖{p.saves}  🖱️{p.clicks}"
                )

        if self.ai_insights:
            print(f"\n{'─'*w}")
            print(f"  AI INSIGHTS & RECOMMENDATIONS")
            print(f"  {'─'*w}")
            for line in self.ai_insights.strip().splitlines():
                print(f"  {line}")

        print(f"\n{'='*w}\n")
