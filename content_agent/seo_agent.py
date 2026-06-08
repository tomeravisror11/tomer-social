import json
import os
from datetime import datetime
from typing import Optional

import anthropic

from seo_report import SEOReport, HashtagSet, SEORecommendation

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """
You are an expert social media SEO strategist and hashtag researcher.

Your job: given a topic, industry, and target platforms — produce a precise, actionable SEO and hashtag plan.

Rules:
- Hashtags must be real, relevant, and actively used — not invented.
- Classify hashtags honestly by volume: high (>1M posts), medium (100K-1M), niche (<100K).
- Niche hashtags are the most valuable for engagement — prioritize them.
- Flag any hashtags that are commonly shadowbanned on that platform.
- SEO keywords should match actual search behavior on each platform.
- Write all text fields in the language specified.

Return ONLY valid JSON — no markdown, no explanation.

JSON structure:
{
  "trending_keywords": ["keyword1", "keyword2", ...],
  "hashtag_sets": [
    {
      "platform": "instagram|facebook|tiktok|linkedin",
      "high_volume": ["#tag", ...],
      "medium_volume": ["#tag", ...],
      "niche": ["#tag", ...],
      "recommended_mix": "e.g. 5 high + 10 medium + 10 niche",
      "avoid": ["#bannedtag", ...]
    }
  ],
  "seo_recommendations": [
    {
      "platform": "instagram|facebook|tiktok|linkedin",
      "primary_keywords": ["kw1", "kw2"],
      "secondary_keywords": ["kw3", "kw4"],
      "title_formula": "how to write the opening line for max reach on this platform",
      "caption_tips": ["tip1", "tip2", "tip3"],
      "alt_text_suggestion": "example alt text for a typical post on this topic",
      "key_insight": "the single most important SEO fact for this platform + topic"
    }
  ],
  "summary": "2-3 sentence strategic summary"
}

Provide:
- 5-8 trending keywords
- 1 hashtag_set per requested platform
- 1 seo_recommendation per requested platform
"""


def _build_prompt(
    topic: str,
    industry: str,
    platforms: list[str],
    content_sample: Optional[str],
    language: str,
) -> str:
    sample_section = ""
    if content_sample:
        sample_section = f"\nContent sample to optimize:\n---\n{content_sample}\n---"

    return f"""SEO Research Request:

Topic          : {topic}
Industry       : {industry}
Platforms      : {', '.join(platforms)}
Language       : {language}
{sample_section}

Return the JSON SEO report. Write all text fields in {language}."""


def _parse_report(
    raw_json: str,
    topic: str,
    industry: str,
    platforms: list[str],
) -> SEOReport:
    data = json.loads(raw_json)

    hashtag_sets = [
        HashtagSet(
            platform=h["platform"],
            high_volume=h.get("high_volume", []),
            medium_volume=h.get("medium_volume", []),
            niche=h.get("niche", []),
            recommended_mix=h.get("recommended_mix", ""),
            avoid=h.get("avoid", []),
        )
        for h in data.get("hashtag_sets", [])
    ]

    seo_recs = [
        SEORecommendation(
            platform=r["platform"],
            primary_keywords=r.get("primary_keywords", []),
            secondary_keywords=r.get("secondary_keywords", []),
            title_formula=r.get("title_formula", ""),
            caption_tips=r.get("caption_tips", []),
            alt_text_suggestion=r.get("alt_text_suggestion", ""),
            key_insight=r.get("key_insight", ""),
        )
        for r in data.get("seo_recommendations", [])
    ]

    return SEOReport(
        id=None,
        topic=topic,
        industry=industry,
        platforms=platforms,
        hashtag_sets=hashtag_sets,
        seo_recommendations=seo_recs,
        trending_keywords=data.get("trending_keywords", []),
        summary=data.get("summary", ""),
        created_at=datetime.now(),
    )


class SEOAgent:
    def __init__(self, api_key: Optional[str] = None):
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY not set.")
        self.client = anthropic.Anthropic(api_key=key)

    def analyze(
        self,
        topic: str,
        industry: str,
        platforms: Optional[list[str]] = None,
        content_sample: Optional[str] = None,
        language: str = "Hebrew",
    ) -> SEOReport:
        platforms = platforms or ["instagram", "facebook", "tiktok", "linkedin"]

        print(f"  Analyzing SEO for: {topic}...", end=" ", flush=True)

        prompt = _build_prompt(topic, industry, platforms, content_sample, language)

        try:
            message = self.client.messages.create(
                model=MODEL,
                max_tokens=4096,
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
            result = _parse_report(raw, topic, industry, platforms)
        except Exception as e:
            print(f"failed\n  Parse Error: {e}\nRaw response:\n{raw[:300]}")
            raise

        print("done")
        return result
