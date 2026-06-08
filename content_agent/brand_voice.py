from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BrandVoice:
    brand_name: str
    industry: str
    tone: str                    # e.g. "friendly and inspiring", "professional and authoritative"
    target_audience: str         # e.g. "women 25-40 interested in fitness"
    key_values: list[str] = field(default_factory=list)   # e.g. ["sustainability", "quality", "community"]
    language: str = "Hebrew"     # default language for content
    avoid: list[str] = field(default_factory=list)        # phrases / topics to avoid

    def to_string(self) -> str:
        values = ", ".join(self.key_values) if self.key_values else "not specified"
        avoid = ", ".join(self.avoid) if self.avoid else "none"
        return (
            f"Brand: {self.brand_name} | Industry: {self.industry}\n"
            f"Tone: {self.tone}\n"
            f"Target audience: {self.target_audience}\n"
            f"Core values: {values}\n"
            f"Language: {self.language}\n"
            f"Avoid: {avoid}"
        )


DEFAULT_BRAND_VOICE = BrandVoice(
    brand_name="My Brand",
    industry="General",
    tone="friendly, engaging, and inspiring",
    target_audience="general audience",
    key_values=["quality", "trust", "value"],
    language="Hebrew",
    avoid=[],
)
