from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class TrendInsight:
    title: str
    description: str
    relevance: str        # high / medium / low
    platform: str         # which platform this trend is relevant for


@dataclass
class ContentIdea:
    title: str
    format: str           # reel, carousel, post, video, article
    platform: str
    hook: str
    why_it_works: str


@dataclass
class PlatformStrategy:
    platform: str
    best_posting_times: list[str]
    content_mix: str      # e.g. "60% reels, 30% carousels, 10% static"
    top_hashtags: list[str]
    tone_recommendation: str
    key_insight: str


@dataclass
class ResearchReport:
    id: Optional[int]
    industry: str
    topic: str
    target_audience: str
    competitors: list[str]
    platforms: list[str]
    trends: list[TrendInsight]
    content_ideas: list[ContentIdea]
    platform_strategies: list[PlatformStrategy]
    summary: str
    created_at: datetime = field(default_factory=datetime.now)

    def print(self):
        w = 64
        print(f"\n{'='*w}")
        print(f"  MARKET RESEARCH REPORT")
        print(f"  Industry : {self.industry}")
        print(f"  Topic    : {self.topic}")
        print(f"  Audience : {self.target_audience}")
        print(f"  Date     : {self.created_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"{'='*w}")

        print(f"\n{'─'*w}")
        print(f"  TRENDS ({len(self.trends)})")
        print(f"{'─'*w}")
        for t in self.trends:
            rel_icon = {"high": "🔥", "medium": "📈", "low": "💡"}.get(t.relevance, "•")
            print(f"  {rel_icon} [{t.platform}] {t.title}")
            print(f"     {t.description}")
            print()

        print(f"{'─'*w}")
        print(f"  CONTENT IDEAS ({len(self.content_ideas)})")
        print(f"{'─'*w}")
        for i, idea in enumerate(self.content_ideas, 1):
            print(f"  {i}. [{idea.platform}] {idea.title}  ({idea.format})")
            print(f"     Hook: {idea.hook}")
            print(f"     Why: {idea.why_it_works}")
            print()

        print(f"{'─'*w}")
        print(f"  PLATFORM STRATEGIES")
        print(f"{'─'*w}")
        for s in self.platform_strategies:
            icons = {"instagram": "📸", "facebook": "📘", "tiktok": "🎵", "linkedin": "💼"}
            icon = icons.get(s.platform, "🌐")
            print(f"  {icon} {s.platform.upper()}")
            print(f"     Best times  : {', '.join(s.best_posting_times)}")
            print(f"     Content mix : {s.content_mix}")
            print(f"     Tone        : {s.tone_recommendation}")
            print(f"     Insight     : {s.key_insight}")
            print(f"     Hashtags    : {' '.join(s.top_hashtags[:8])}")
            print()

        print(f"{'─'*w}")
        print(f"  SUMMARY")
        print(f"{'─'*w}")
        print(f"  {self.summary}")
        print(f"\n{'='*w}\n")
