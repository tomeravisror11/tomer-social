import re
from datetime import datetime
from typing import Optional

import database as db
from security_report import SecurityReport, AuditEntry, SafetyAlert, AlertSeverity

# ── Sensitive data patterns ───────────────────────────────────────────────────

_PATTERNS: list[tuple[str, str, AlertSeverity, str]] = [
    # (pattern, field_label, severity, recommendation)
    (
        r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
        "Email address",
        AlertSeverity.HIGH,
        "Remove email addresses from public posts to protect privacy.",
    ),
    (
        r"\b(?:\+972|0)(?:5[0-9]|[23489])\d{7}\b",
        "Israeli phone number",
        AlertSeverity.HIGH,
        "Remove phone numbers. Use a contact form or business page link instead.",
    ),
    (
        r"\b(?:\d[ \-]?){13,16}\b",
        "Possible credit card number",
        AlertSeverity.CRITICAL,
        "Critical: remove any numbers that could be mistaken for payment card data.",
    ),
    (
        r"(?i)(password|secret|api[_\-]?key|token|bearer)\s*[:=]\s*\S+",
        "Credential / API key",
        AlertSeverity.CRITICAL,
        "Critical: never publish credentials. Rotate any exposed keys immediately.",
    ),
    (
        r"(?i)\b(sk-[a-zA-Z0-9]{20,}|AKIA[A-Z0-9]{16})",
        "API secret key",
        AlertSeverity.CRITICAL,
        "Critical: API key detected. Remove and rotate immediately.",
    ),
    (
        r"\b\d{9}\b",
        "Possible ID number",
        AlertSeverity.MEDIUM,
        "Check if this 9-digit number is an Israeli ID. Remove if so.",
    ),
    (
        r"(?i)\b(http[s]?://(?:localhost|127\.0\.0\.1|192\.168|10\.\d+\.\d+))",
        "Internal / localhost URL",
        AlertSeverity.MEDIUM,
        "Remove internal URLs before publishing.",
    ),
]

_REDACT_RE = re.compile(r"[a-zA-Z0-9]")


def _redact(text: str, match: re.Match) -> str:
    """Return a redacted snippet: first 4 chars visible, rest replaced with *"""
    s = match.group()
    visible = s[:4]
    hidden = _REDACT_RE.sub("*", s[4:])
    return visible + hidden


def scan_content(content: str, post_id: Optional[int] = None) -> list[SafetyAlert]:
    alerts: list[SafetyAlert] = []
    for pattern, label, severity, recommendation in _PATTERNS:
        for match in re.finditer(pattern, content):
            snippet = _redact(content, match)
            alerts.append(
                SafetyAlert(
                    severity=severity,
                    post_id=post_id,
                    field="content",
                    pattern=label,
                    snippet=snippet,
                    recommendation=recommendation,
                )
            )
    return alerts


# ── SecurityAgent ─────────────────────────────────────────────────────────────

class SecurityAgent:
    def scan_post(self, post_id: int) -> list[SafetyAlert]:
        """Scan a single saved post for sensitive data. Logs the scan."""
        post = db.get_post(post_id)
        if not post:
            raise ValueError(f"Post #{post_id} not found.")
        alerts = scan_content(post.content, post_id=post_id)
        db.log_action(
            entity_type="post",
            entity_id=post_id,
            action="scanned",
            details=f"Security scan: {len(alerts)} alert(s) found.",
        )
        return alerts

    def scan_all_drafts(self) -> list[SafetyAlert]:
        """Scan every draft post — call before bulk-scheduling."""
        from models import PostStatus
        posts = db.list_posts(status=PostStatus.DRAFT)
        all_alerts: list[SafetyAlert] = []
        for post in posts:
            alerts = scan_content(post.content, post_id=post.id)
            all_alerts.extend(alerts)
        db.log_action(
            entity_type="system",
            action="bulk_scan",
            details=f"Scanned {len(posts)} draft(s). {len(all_alerts)} alert(s) total.",
        )
        return all_alerts

    def generate_report(self, audit_limit: int = 30) -> SecurityReport:
        stats = db.get_system_stats()
        raw_entries = db.get_audit_log(limit=audit_limit)

        entries = [
            AuditEntry(
                id=e["id"],
                entity_type=e["entity_type"],
                entity_id=e["entity_id"],
                action=e["action"],
                actor=e["actor"],
                details=e["details"],
                timestamp=e["timestamp"],
            )
            for e in raw_entries
        ]

        # Scan all posts for alerts
        all_posts = db.list_posts()
        alerts: list[SafetyAlert] = []
        for post in all_posts:
            alerts.extend(scan_content(post.content, post_id=post.id))

        db.log_action(
            entity_type="system",
            action="security_report",
            details=f"Report generated. {len(alerts)} alert(s) across {len(all_posts)} post(s).",
        )

        return SecurityReport(
            total_posts=stats["total_posts"],
            total_research_reports=stats["total_research_reports"],
            total_seo_reports=stats["total_seo_reports"],
            recent_audit_entries=entries,
            safety_alerts=alerts,
            failed_posts=stats["failed_posts"],
            published_posts=stats["published_posts"],
            generated_at=datetime.now(),
        )
