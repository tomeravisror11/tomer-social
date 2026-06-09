import json
import os
from datetime import datetime
from typing import Optional

import anthropic

from research_report import ResearchReport, TrendInsight, ContentIdea, PlatformStrategy

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """
You are an expert social media market researcher and strategist.

You will receive a research request and must return a structured JSON report.
Your analysis must be deep, specific, and actionable — not generic.
Base your insights on real platform behavior, content patterns, and audience psychology.

Return ONLY valid JSON — no markdown, no explanation, no extra text.

JSON structure:
{
  "trends": [
    {
      "title": "short trend name",
      "description": "1-2 sentences explaining the trend and why it matters",
      "relevance": "high|medium|low",
      "platform": "instagram|facebook|tiktok|linkedin|all"
    }
  ],
  "content_ideas": [
    {
      "title": "content idea title",
      "format": "reel|carousel|post|video|article|story",
      "platform": "instagram|facebook|tiktok|linkedin",
      "hook": "the opening line or visual hook",
      "why_it_works": "why this will perform well for this audience"
    }
  ],
  "platform_strategies": [
    {
      "platform": "instagram|facebook|tiktok|linkedin",
      "best_posting_times": ["09:00", "18:00"],
      "content_mix": "e.g. 50% reels, 30% carousels, 20% stories",
      "top_hashtags": ["#tag1", "#tag2", ...],
      "tone_recommendation": "short description of ideal tone",
      "key_insight": "the single most important insight for this platform"
    }
  ],
  "summary": "2-3 sentence executive summary with the top strategic recommendation"
}

Provide exactly:
- 5 trends
- 8 content ideas (2 per platform)
- 1 strategy entry per requested platform
"""


def _build_prompt(
    industry: str,
    topic: str,
    target_audience: str,
    platforms: list[str],
    competitors: list[str],
    language: str,
) -> str:
    comp_str = ", ".join(competitors) if competitors else "none provided"
    plat_str = ", ".join(platforms)
    return f"""Research Request:

Industry       : {industry}
Topic/Focus    : {topic}
Target Audience: {target_audience}
Platforms      : {plat_str}
Competitors    : {comp_str}
Content Language: {language}

Analyze this market and return the JSON report.
Write all text fields (titles, descriptions, insights) in {language}.
"""


def _parse_report(
    raw_json: str,
    industry: str,
    topic: str,
    target_audience: str,
    competitors: list[str],
    platforms: list[str],
) -> ResearchReport:
    data = json.loads(raw_json)

    trends = [
        TrendInsight(
            title=t["title"],
            description=t["description"],
            relevance=t["relevance"],
            platform=t["platform"],
        )
        for t in data.get("trends", [])
    ]

    ideas = [
        ContentIdea(
            title=i["title"],
            format=i["format"],
            platform=i["platform"],
            hook=i["hook"],
            why_it_works=i["why_it_works"],
        )
        for i in data.get("content_ideas", [])
    ]

    strategies = [
        PlatformStrategy(
            platform=s["platform"],
            best_posting_times=s["best_posting_times"],
            content_mix=s["content_mix"],
            top_hashtags=s["top_hashtags"],
            tone_recommendation=s["tone_recommendation"],
            key_insight=s["key_insight"],
        )
        for s in data.get("platform_strategies", [])
    ]

    return ResearchReport(
        id=None,
        industry=industry,
        topic=topic,
        target_audience=target_audience,
        competitors=competitors,
        platforms=platforms,
        trends=trends,
        content_ideas=ideas,
        platform_strategies=strategies,
        summary=data.get("summary", ""),
        created_at=datetime.now(),
    )


class ResearchAgent:
    def __init__(self, api_key: Optional[str] = None):
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY not set.")
        self.client = anthropic.Anthropic(api_key=key)

    def research(
        self,
        industry: str,
        topic: str,
        target_audience: str,
        platforms: Optional[list[str]] = None,
        competitors: Optional[list[str]] = None,
        language: str = "Hebrew",
    ) -> ResearchReport:
        platforms = platforms or ["instagram", "facebook", "tiktok", "linkedin"]
        competitors = competitors or []

        print(f"  Researching: {topic} in {industry}...", end=" ", flush=True)

        prompt = _build_prompt(industry, topic, target_audience, platforms, competitors, language)

        try:
            message = self.client.messages.create(
                model=MODEL,
                max_tokens=8192,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as e:
            print(f"failed\n  API Error: {e}")
            raise

        raw = message.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        try:
            result = _parse_report(raw, industry, topic, target_audience, competitors, platforms)
        except Exception as e:
            print(f"failed\n  Parse Error: {e}\nRaw response:\n{raw[:300]}")
            raise

        print("done")
        return result
