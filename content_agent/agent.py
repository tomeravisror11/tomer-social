import os
from dataclasses import dataclass
from typing import Optional
import anthropic

from brand_voice import BrandVoice, DEFAULT_BRAND_VOICE
from platforms import instagram, facebook, tiktok, linkedin

MODEL = "claude-sonnet-4-6"

PLATFORMS = {
    "instagram": instagram,
    "facebook": facebook,
    "tiktok": tiktok,
    "linkedin": linkedin,
}


@dataclass
class PlatformContent:
    platform: str
    content: str


@dataclass
class ContentResult:
    topic: str
    platforms: list[PlatformContent]

    def print(self):
        print(f"\n{'='*60}")
        print(f"  CONTENT RESULT — Topic: {self.topic}")
        print(f"{'='*60}")
        for pc in self.platforms:
            print(f"\n{'─'*60}")
            print(f"  {pc.platform.upper()}")
            print(f"{'─'*60}")
            print(pc.content)
        print(f"\n{'='*60}\n")


class ContentAgent:
    def __init__(self, api_key: Optional[str] = None, brand_voice: Optional[BrandVoice] = None):
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY not set. Add it to .env or pass api_key=")
        self.client = anthropic.Anthropic(api_key=key)
        self.brand_voice = brand_voice or DEFAULT_BRAND_VOICE

    def _generate(self, platform_name: str, topic: str) -> str:
        module = PLATFORMS[platform_name]
        message = self.client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=module.SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": module.build_prompt(topic, self.brand_voice.to_string())}
            ],
        )
        return message.content[0].text

    def generate(
        self,
        topic: str,
        platforms: Optional[list[str]] = None,
    ) -> ContentResult:
        target_platforms = platforms or list(PLATFORMS.keys())
        results = []
        for p in target_platforms:
            if p not in PLATFORMS:
                raise ValueError(f"Unknown platform '{p}'. Choose from: {list(PLATFORMS.keys())}")
            print(f"  Generating {p}...", end=" ", flush=True)
            try:
                content = self._generate(p, topic)
                print("done")
            except Exception as e:
                print(f"failed ({e})")
                continue
            results.append(PlatformContent(platform=p, content=content))
        return ContentResult(topic=topic, platforms=results)
