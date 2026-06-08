from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class PlanPhase:
    phase_number: int
    name: str
    description: str
    steps: list[str]
    agents_involved: list[str]    # e.g. ["research", "seo", "content"]
    estimated_effort: str         # e.g. "2-3 hours", "1 day"


@dataclass
class AgentTask:
    agent_name: str               # "research" | "seo" | "security" | "analytics" | "content"
    purpose: str                  # why we're running this agent as part of the plan
    parameters: dict              # kwargs to pass to the agent


@dataclass
class PlannerReport:
    id: Optional[int]
    feature_name: str
    objective: str
    complexity: str               # low / medium / high
    phases: list[PlanPhase]
    agent_tasks: list[AgentTask]
    files_to_create: list[str]
    files_to_modify: list[str]
    db_changes: list[str]
    security_notes: list[str]
    success_criteria: list[str]
    summary: str
    created_at: datetime = field(default_factory=datetime.now)

    def print(self):
        w = 64
        complexity_icon = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(self.complexity, "⚪")
        print(f"\n{'='*w}")
        print(f"  FEATURE PLAN: {self.feature_name}")
        print(f"  Complexity: {complexity_icon} {self.complexity.upper()}")
        print(f"  Date: {self.created_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"{'='*w}")

        print(f"\n  OBJECTIVE\n  {'─'*50}")
        print(f"  {self.objective}")

        if self.phases:
            print(f"\n  IMPLEMENTATION PHASES\n  {'─'*50}")
            for phase in self.phases:
                print(f"\n  Phase {phase.phase_number}: {phase.name}  [{phase.estimated_effort}]")
                print(f"  {phase.description}")
                for step in phase.steps:
                    print(f"    • {step}")
                if phase.agents_involved:
                    print(f"    → Agents: {', '.join(phase.agents_involved)}")

        if self.files_to_create:
            print(f"\n  FILES TO CREATE\n  {'─'*50}")
            for f in self.files_to_create:
                print(f"  + {f}")

        if self.files_to_modify:
            print(f"\n  FILES TO MODIFY\n  {'─'*50}")
            for f in self.files_to_modify:
                print(f"  ~ {f}")

        if self.db_changes:
            print(f"\n  DATABASE CHANGES\n  {'─'*50}")
            for c in self.db_changes:
                print(f"  • {c}")

        if self.security_notes:
            print(f"\n  SECURITY NOTES\n  {'─'*50}")
            for n in self.security_notes:
                print(f"  ⚠  {n}")

        if self.success_criteria:
            print(f"\n  SUCCESS CRITERIA\n  {'─'*50}")
            for c in self.success_criteria:
                print(f"  ✓ {c}")

        print(f"\n  SUMMARY\n  {'─'*50}")
        print(f"  {self.summary}")
        print(f"\n{'='*w}\n")
