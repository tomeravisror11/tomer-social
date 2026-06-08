from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AuditEntry:
    id: int
    entity_type: str        # post / research_report / seo_report / system
    entity_id: Optional[int]
    action: str             # created / updated / deleted / scheduled / published / scanned
    actor: str              # "system" or user name
    details: str            # human-readable description
    timestamp: datetime

    def display(self) -> str:
        ts = self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        eid = f"#{self.entity_id}" if self.entity_id else "—"
        return f"  [{ts}] {self.actor:<10} {self.action:<12} {self.entity_type:<18} {eid:<6} {self.details}"


@dataclass
class SafetyAlert:
    severity: AlertSeverity
    post_id: Optional[int]
    field: str              # which field triggered the alert
    pattern: str            # what pattern was found
    snippet: str            # the offending text (redacted)
    recommendation: str

    def display(self) -> str:
        sev_icon = {"low": "💡", "medium": "⚠️ ", "high": "🚨", "critical": "🔴"}.get(self.severity.value, "•")
        pid = f"post #{self.post_id}" if self.post_id else "content"
        return (
            f"  {sev_icon} [{self.severity.value.upper()}] {pid} — {self.field}\n"
            f"     Found   : {self.snippet}\n"
            f"     Action  : {self.recommendation}"
        )


@dataclass
class SecurityReport:
    total_posts: int
    total_research_reports: int
    total_seo_reports: int
    recent_audit_entries: list[AuditEntry]
    safety_alerts: list[SafetyAlert]
    failed_posts: int
    published_posts: int
    generated_at: datetime = field(default_factory=datetime.now)

    def print(self):
        w = 64
        print(f"\n{'='*w}")
        print(f"  SECURITY & AUDIT REPORT")
        print(f"  Generated: {self.generated_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"{'='*w}")

        print(f"\n  SYSTEM OVERVIEW")
        print(f"  {'─'*40}")
        print(f"  Posts total     : {self.total_posts}")
        print(f"  Published       : {self.published_posts}")
        print(f"  Failed          : {self.failed_posts}")
        print(f"  Research reports: {self.total_research_reports}")
        print(f"  SEO reports     : {self.total_seo_reports}")

        if self.safety_alerts:
            print(f"\n{'─'*w}")
            print(f"  SAFETY ALERTS ({len(self.safety_alerts)})")
            print(f"{'─'*w}")
            for alert in self.safety_alerts:
                print(alert.display())
                print()
        else:
            print(f"\n  ✅ No safety alerts found.")

        if self.recent_audit_entries:
            print(f"\n{'─'*w}")
            print(f"  RECENT ACTIVITY (last {len(self.recent_audit_entries)} entries)")
            print(f"{'─'*w}")
            for entry in self.recent_audit_entries:
                print(entry.display())

        print(f"\n{'='*w}\n")
