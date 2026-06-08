import json
import os
from datetime import datetime
from typing import Optional

import anthropic

import database as db
from analytics_report import AnalyticsReport, PostMetrics, PlatformSummary

MODEL = "claude-sonnet-4-6"

INSIGHTS_SYSTEM = """
You are an expert social media analytics consultant.

You receive performance data for social media posts and must return actionable insights.

Rules:
- Be specific — cite actual numbers from the data.
- Identify the best-performing platform and explain why based on the data.
- Spot content patterns in top posts (topic type, format, platform).
- Give 3-5 concrete, prioritized recommendations for the next campaign.
- Write in the language specified.
- Keep the response to 200-300 words, structured with clear bullet points.
"""


def _build_insights_prompt(
    platform_summaries: list[PlatformSummary],
    top_posts: list[PostMetrics],
    language: str,
) -> str:
    plat_data = []
    for s in platform_summaries:
        plat_data.append({
            "platform": s.platform,
            "posts": s.post_count,
            "total_views": s.total_views,
            "total_likes": s.total_likes,
            "total_comments": s.total_comments,
            "total_shares": s.total_shares,
            "avg_engagement_rate_pct": s.avg_engagement_rate,
        })

    top_data = []
    for p in top_posts:
        top_data.append({
            "post_id": p.post_id,
            "platform": p.platform,
            "topic": p.topic,
            "views": p.views,
            "engagement_rate_pct": p.engagement_rate(),
            "likes": p.likes,
            "comments": p.comments,
            "shares": p.shares,
        })

    return f"""Analytics Data:

Platform summaries:
{json.dumps(plat_data, ensure_ascii=False, indent=2)}

Top performing posts:
{json.dumps(top_data, ensure_ascii=False, indent=2)}

Language: {language}

Provide your insights and recommendations."""


class AnalyticsAgent:
    def __init__(self, api_key: Optional[str] = None):
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY not set.")
        self.client = anthropic.Anthropic(api_key=key)

    def record_metrics(
        self,
        post_id: int,
        views: int = 0,
        likes: int = 0,
        comments: int = 0,
        shares: int = 0,
        saves: int = 0,
        clicks: int = 0,
    ) -> None:
        db.upsert_metrics(post_id, views, likes, comments, shares, saves, clicks)
        db.log_action(
            "post", "metrics_updated",
            f"views:{views} likes:{likes} comments:{comments} shares:{shares}",
            entity_id=post_id,
        )

    def generate_report(
        self,
        period_label: str = "All time",
        top_n: int = 5,
        language: str = "Hebrew",
    ) -> AnalyticsReport:
        all_metrics_raw = db.get_all_metrics()
        by_platform_raw = db.get_metrics_by_platform()

        if not all_metrics_raw:
            return AnalyticsReport(
                period_label=period_label,
                total_posts_tracked=0,
                platform_summaries=[],
                top_posts=[],
                ai_insights="No metrics recorded yet. Use 'record' to add post performance data.",
                generated_at=datetime.now(),
            )

        all_metrics = [
            PostMetrics(
                id=r["id"],
                post_id=r["post_id"],
                platform=r["platform"],
                topic=r["topic"],
                views=r["views"],
                likes=r["likes"],
                comments=r["comments"],
                shares=r["shares"],
                saves=r["saves"],
                clicks=r["clicks"],
                recorded_at=r["recorded_at"],
            )
            for r in all_metrics_raw
        ]

        platform_summaries = []
        for plat, row in by_platform_raw.items():
            plat_metrics = [m for m in all_metrics if m.platform == plat]
            eng_rates = [m.engagement_rate() for m in plat_metrics if m.views > 0]
            avg_eng = round(sum(eng_rates) / len(eng_rates), 2) if eng_rates else 0.0
            platform_summaries.append(
                PlatformSummary(
                    platform=plat,
                    post_count=row["post_count"],
                    total_views=row["total_views"] or 0,
                    total_likes=row["total_likes"] or 0,
                    total_comments=row["total_comments"] or 0,
                    total_shares=row["total_shares"] or 0,
                    total_saves=row["total_saves"] or 0,
                    total_clicks=row["total_clicks"] or 0,
                    avg_engagement_rate=avg_eng,
                )
            )
        platform_summaries.sort(key=lambda s: s.total_views, reverse=True)

        top_posts = sorted(all_metrics, key=lambda m: m.total_engagement(), reverse=True)[:top_n]

        print("  Generating AI insights...", end=" ", flush=True)
        try:
            message = self.client.messages.create(
                model=MODEL,
                max_tokens=1024,
                system=INSIGHTS_SYSTEM,
                messages=[{
                    "role": "user",
                    "content": _build_insights_prompt(platform_summaries, top_posts, language),
                }],
            )
            ai_insights = message.content[0].text.strip()
            print("done")
        except Exception as e:
            print(f"failed ({e})")
            ai_insights = "AI insights unavailable — check your API key and connection."

        db.log_action("system", "analytics_report", f"Report generated. {len(all_metrics)} posts tracked.")

        return AnalyticsReport(
            period_label=period_label,
            total_posts_tracked=len(all_metrics),
            platform_summaries=platform_summaries,
            top_posts=top_posts,
            ai_insights=ai_insights,
            generated_at=datetime.now(),
        )
