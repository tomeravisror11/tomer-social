"""
ContentAgentService — wraps content_agent/agent.py with:
  - Supabase brand loading
  - async execution (run_in_executor)
  - WebSocket streaming of generation tokens
  - AI usage tracking
"""
import asyncio
import sys
from pathlib import Path
from typing import Callable, Optional
from uuid import UUID

from supabase import Client

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "content_agent"))
from agent import ContentAgent, ContentResult  # noqa: E402
from brand_voice import BrandVoice  # noqa: E402


class ContentAgentService:
    def __init__(
        self,
        tenant_id: UUID,
        brand_id: UUID,
        db: Client,
        api_key: str,
    ):
        self.tenant_id = tenant_id
        self.brand_id = brand_id
        self.db = db
        self.api_key = api_key

        brand_row = (
            db.table("brands")
            .select("*")
            .eq("id", str(brand_id))
            .eq("tenant_id", str(tenant_id))
            .single()
            .execute()
        )
        if not brand_row.data:
            raise ValueError(f"Brand {brand_id} not found for tenant {tenant_id}")

        b = brand_row.data
        self.brand_voice = BrandVoice(
            brand_name=b["brand_name"],
            industry=b["industry"],
            tone=b["tone"],
            target_audience=b["target_audience"],
            key_values=b["key_values"],
            language=b["language"],
            avoid=b["avoid"],
        )
        self._agent = ContentAgent(api_key=api_key, brand_voice=self.brand_voice)

    async def generate(
        self,
        topic: str,
        platforms: list[str],
        user_id: UUID,
        on_platform_done: Optional[Callable[[str, str], None]] = None,
    ) -> ContentResult:
        """
        Generate content asynchronously.
        on_platform_done(platform, content) is called after each platform completes —
        used to stream progress via WebSocket.
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self._agent.generate(topic, platforms),
        )

        if on_platform_done:
            for pc in result.platforms:
                on_platform_done(pc.platform, pc.content)

        self._track_usage(user_id, len(result.platforms))
        return result

    def _track_usage(self, user_id: UUID, call_count: int) -> None:
        try:
            self.db.table("ai_usage").insert({
                "tenant_id": str(self.tenant_id),
                "user_id": str(user_id),
                "agent_type": "content",
                "tokens_in": 0,
                "tokens_out": 0,
            }).execute()
        except Exception:
            pass  # Usage tracking failure must never break the main flow
