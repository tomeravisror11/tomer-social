from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class HashtagSet:
    platform: str
    high_volume: list[str]    # >1M posts
    medium_volume: list[str]  # 100K-1M posts
    niche: list[str]          # <100K posts — best engagement rate
    recommended_mix: str      # e.g. "5 high + 10 medium + 10 niche"
    avoid: list[str]          # banned or shadowbanned tags

    def all_tags(self) -> list[str]:
        return self.high_volume + self.medium_volume + self.niche

    def formatted(self) -> str:
        return " ".join(self.all_tags())


@dataclass
class SEORecommendation:
    platform: str
    primary_keywords: list[str]       # keywords to include in the post body
    secondary_keywords: list[str]     # supporting keywords
    title_formula: str                # how to write the opening line for max reach
    caption_tips: list[str]           # specific tips for this platform
    alt_text_suggestion: str          # for image/video accessibility + SEO
    key_insight: str                  # single most important SEO tip for this platform


@dataclass
class SEOReport:
    id: Optional[int]
    topic: str
    industry: str
    platforms: list[str]
    hashtag_sets: list[HashtagSet]
    seo_recommendations: list[SEORecommendation]
    trending_keywords: list[str]      # cross-platform hot keywords right now
    summary: str
    created_at: datetime = field(default_factory=datetime.now)

    def print(self):
        w = 64
        icons = {"instagram": "📸", "facebook": "📘", "tiktok": "🎵", "linkedin": "💼"}

        print(f"\n{'='*w}")
        print(f"  SEO & HASHTAG REPORT")
        print(f"  Topic    : {self.topic}")
        print(f"  Industry : {self.industry}")
        print(f"  Date     : {self.created_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"{'='*w}")

        print(f"\n  🔑 TRENDING KEYWORDS")
        print(f"  {', '.join(self.trending_keywords)}")

        for hs in self.hashtag_sets:
            icon = icons.get(hs.platform, "🌐")
            print(f"\n{'─'*w}")
            print(f"  {icon} {hs.platform.upper()} — HASHTAGS  (mix: {hs.recommended_mix})")
            print(f"{'─'*w}")
            if hs.high_volume:
                print(f"  🔥 High volume  : {' '.join(hs.high_volume)}")
            if hs.medium_volume:
                print(f"  📈 Medium volume: {' '.join(hs.medium_volume)}")
            if hs.niche:
                print(f"  🎯 Niche        : {' '.join(hs.niche)}")
            if hs.avoid:
                print(f"  ⛔ Avoid        : {' '.join(hs.avoid)}")

        for rec in self.seo_recommendations:
            icon = icons.get(rec.platform, "🌐")
            print(f"\n{'─'*w}")
            print(f"  {icon} {rec.platform.upper()} — SEO TIPS")
            print(f"{'─'*w}")
            print(f"  Primary keywords  : {', '.join(rec.primary_keywords)}")
            print(f"  Secondary keywords: {', '.join(rec.secondary_keywords)}")
            print(f"  Title formula     : {rec.title_formula}")
            print(f"  Alt text          : {rec.alt_text_suggestion}")
            print(f"  Key insight       : {rec.key_insight}")
            if rec.caption_tips:
                print(f"  Tips:")
                for tip in rec.caption_tips:
                    print(f"    • {tip}")

        print(f"\n{'─'*w}")
        print(f"  SUMMARY")
        print(f"{'─'*w}")
        print(f"  {self.summary}")
        print(f"\n{'='*w}\n")
