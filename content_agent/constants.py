PLATFORM_ICONS = {
    "instagram": "📸",
    "facebook":  "📘",
    "tiktok":    "🎵",
    "linkedin":  "💼",
}

STATUS_LABELS = {
    "draft":     "[ DRAFT     ]",
    "scheduled": "[ SCHEDULED ]",
    "published": "[ PUBLISHED ]",
    "failed":    "[ FAILED    ]",
}

ALL_PLATFORMS = ["instagram", "facebook", "tiktok", "linkedin"]

CRM_WIDTH = 64


def platform_icon(platform: str) -> str:
    return PLATFORM_ICONS.get(platform, "🌐")


def status_label(status: str) -> str:
    return STATUS_LABELS.get(status, f"[{status}]")
