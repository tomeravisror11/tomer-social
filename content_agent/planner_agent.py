import json
import os
from datetime import datetime
from typing import Optional

import anthropic

from planner_report import PlannerReport, PlanPhase, AgentTask

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """
You are the master planner for a social media marketing CRM system built in Python.

The CRM has these existing agents:
- ContentAgent       (agent.py)          — generates posts for Instagram, Facebook, TikTok, LinkedIn
- ResearchAgent      (research_agent.py) — market research, trends, competitor analysis
- SEOAgent           (seo_agent.py)      — hashtag optimization, SEO keywords
- AnalyticsAgent     (analytics_agent.py)— post performance metrics and insights
- SecurityAgent      (security_agent.py) — scans content for sensitive data leaks
- ContentCalendar    (content_calendar.py)— manages post scheduling lifecycle

Database: SQLite with tables: posts, research_reports, seo_reports, brand_config, post_metrics, audit_log
Stack: Python 3.12, Anthropic Claude API (claude-sonnet-4-6), Tkinter GUI
Language of the system: Hebrew

When given a feature description, produce a complete, structured implementation plan.
Return ONLY valid JSON — no markdown, no explanation.

JSON structure:
{
  "feature_name": "short name for the feature",
  "objective": "1-2 sentences: what this feature does and why",
  "complexity": "low|medium|high",
  "phases": [
    {
      "phase_number": 1,
      "name": "phase name",
      "description": "what happens in this phase",
      "steps": ["step 1", "step 2", "..."],
      "agents_involved": ["research", "seo", "content", "analytics", "security"],
      "estimated_effort": "e.g. 2-3 hours"
    }
  ],
  "agent_tasks": [
    {
      "agent_name": "research|seo|security|analytics|content",
      "purpose": "why we run this agent as part of this plan",
      "parameters": {}
    }
  ],
  "files_to_create": ["content_agent/new_agent.py", "content_agent/new_report.py"],
  "files_to_modify": ["content_agent/crm.py", "content_agent/gui.py", "content_agent/database.py"],
  "db_changes": ["Add table: ...", "Add column to posts: ..."],
  "security_notes": ["any security concerns specific to this feature"],
  "success_criteria": ["the feature works when...", "..."],
  "summary": "2-3 sentence executive summary of the implementation approach"
}

Rules:
- Be specific to the existing codebase structure — reference actual file names
- For new agents, always follow the pattern: <name>_agent.py + <name>_report.py + <name>_cli.py
- Identify which existing agents should be involved and why
- Flag any database schema changes needed
- Always include security considerations
- Phases should be ordered logically (data layer first, then business logic, then UI)
- Write all descriptive text in Hebrew
"""


def _build_prompt(feature_description: str, brand_context: str) -> str:
    return f"""תכנן את הפיצ'ר הבא עבור מערכת ה-CRM:

תיאור הפיצ'ר:
{feature_description}

הקשר מותג:
{brand_context}

תאריך: {datetime.now().strftime('%Y-%m-%d')}

החזר תוכנית מפורטת כ-JSON.
"""


def _parse_report(raw_json: str) -> PlannerReport:
    data = json.loads(raw_json)

    phases = [
        PlanPhase(
            phase_number=p["phase_number"],
            name=p["name"],
            description=p["description"],
            steps=p.get("steps", []),
            agents_involved=p.get("agents_involved", []),
            estimated_effort=p.get("estimated_effort", ""),
        )
        for p in data.get("phases", [])
    ]

    agent_tasks = [
        AgentTask(
            agent_name=t["agent_name"],
            purpose=t["purpose"],
            parameters=t.get("parameters", {}),
        )
        for t in data.get("agent_tasks", [])
    ]

    return PlannerReport(
        id=None,
        feature_name=data.get("feature_name", ""),
        objective=data.get("objective", ""),
        complexity=data.get("complexity", "medium"),
        phases=phases,
        agent_tasks=agent_tasks,
        files_to_create=data.get("files_to_create", []),
        files_to_modify=data.get("files_to_modify", []),
        db_changes=data.get("db_changes", []),
        security_notes=data.get("security_notes", []),
        success_criteria=data.get("success_criteria", []),
        summary=data.get("summary", ""),
        created_at=datetime.now(),
    )


class PlannerAgent:
    """
    Plans new features and orchestrates the other CRM agents to gather
    the context needed before generating the implementation plan.
    """

    def __init__(self, api_key: Optional[str] = None):
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY not set.")
        self.client = anthropic.Anthropic(api_key=key)
        self._api_key = key

    # ── Sub-agent runners ──────────────────────────────────────────────────────

    def _run_research(self, topic: str, industry: str, audience: str) -> str:
        try:
            from research_agent import ResearchAgent
            agent = ResearchAgent(api_key=self._api_key)
            print("    → Running ResearchAgent for feature context...")
            report = agent.research(
                industry=industry,
                topic=topic,
                target_audience=audience,
            )
            return report.summary
        except Exception as e:
            return f"Research unavailable: {e}"

    def _run_seo(self, topic: str, industry: str) -> str:
        try:
            from seo_agent import SEOAgent
            agent = SEOAgent(api_key=self._api_key)
            print("    → Running SEOAgent for feature context...")
            report = agent.analyze(
                topic=topic,
                industry=industry,
                platforms=["instagram", "facebook", "tiktok", "linkedin"],
            )
            return report.summary
        except Exception as e:
            return f"SEO analysis unavailable: {e}"

    def _run_security(self) -> str:
        try:
            from security_agent import SecurityAgent
            import database as db
            agent = SecurityAgent(api_key=self._api_key)
            print("    → Running SecurityAgent for baseline audit...")
            posts = db.list_posts()
            if not posts:
                return "No posts to audit."
            report = agent.scan_posts(posts[:10])
            alerts = [a.message for a in report.alerts if a.severity in ("critical", "high")]
            return f"Security baseline: {len(alerts)} high/critical alerts found." if alerts else "Security baseline: clean."
        except Exception as e:
            return f"Security scan unavailable: {e}"

    # ── Main plan method ───────────────────────────────────────────────────────

    def plan(
        self,
        feature_description: str,
        industry: str = "Social Media Marketing",
        target_audience: str = "general audience",
        brand_name: str = "My Brand",
        language: str = "Hebrew",
        run_sub_agents: bool = True,
    ) -> PlannerReport:
        print(f"  Planning: {feature_description[:60]}...", flush=True)

        # Gather context from other agents if requested
        context_parts = [f"Brand: {brand_name} | Industry: {industry} | Language: {language}"]

        if run_sub_agents:
            research_summary = self._run_research(feature_description, industry, target_audience)
            context_parts.append(f"Market Research Context:\n{research_summary}")

            seo_summary = self._run_seo(feature_description, industry)
            context_parts.append(f"SEO Context:\n{seo_summary}")

            security_summary = self._run_security()
            context_parts.append(f"Security Baseline:\n{security_summary}")

        brand_context = "\n\n".join(context_parts)
        prompt = _build_prompt(feature_description, brand_context)

        try:
            message = self.client.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as e:
            print(f"  failed\n  API Error: {e}")
            raise

        raw = message.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        try:
            report = _parse_report(raw)
        except Exception as e:
            print(f"  Parse Error: {e}\nRaw:\n{raw[:300]}")
            raise

        print("  done ✓")
        return report
