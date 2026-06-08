"""
Social Media CRM — Central Command
Run: python crm.py
"""
import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import database as db
from brand_voice import BrandVoice, DEFAULT_BRAND_VOICE
from constants import platform_icon, status_label, CRM_WIDTH as W

db.init_db()


# ── API key guard ─────────────────────────────────────────────────────────────

def _check_api_key() -> bool:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return True
    print(f"\n{'!'*W}")
    print("  ANTHROPIC_API_KEY not found.")
    print(f"  1. Copy .env.example → .env")
    print(f"  2. Add your key:  ANTHROPIC_API_KEY=sk-ant-...")
    print(f"  You can still use Calendar, Security, and Analytics")
    print(f"  (non-AI features) without a key.")
    print(f"{'!'*W}\n")
    return False


# ── Brand voice helpers ───────────────────────────────────────────────────────

def _load_active_brand() -> BrandVoice:
    data = db.load_brand()
    if not data:
        return DEFAULT_BRAND_VOICE
    return BrandVoice(
        brand_name=data["brand_name"],
        industry=data["industry"],
        tone=data["tone"],
        target_audience=data["target_audience"],
        key_values=data["key_values"],
        language=data["language"],
        avoid=data["avoid"],
    )


# ── Display helpers ───────────────────────────────────────────────────────────

def _header(title: str):
    print(f"\n{'═'*W}")
    print(f"  {title}")
    print(f"{'═'*W}")


def _section(title: str):
    print(f"\n  {'─'*50}")
    print(f"  {title}")
    print(f"  {'─'*50}")


def _menu(options: list[tuple[str, str]]) -> str:
    print()
    for key, label in options:
        if key:
            print(f"  {key}. {label}")
        else:
            print()
    return input("\n  Choose: ").strip()


def _api_required(fn):
    """Decorator: shows warning if no API key but still enters the menu."""
    def wrapper(*args, **kwargs):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print(f"\n  ⚠️  No ANTHROPIC_API_KEY — AI features will not work.")
            print(f"  Configure it in Settings → API Key.\n")
        return fn(*args, **kwargs)
    return wrapper


# ── Dashboard ─────────────────────────────────────────────────────────────────

def _dashboard():
    stats = db.get_system_stats()
    brand = _load_active_brand()
    from models import PostStatus
    all_posts = db.list_posts()
    drafts    = sum(1 for p in all_posts if p.status == PostStatus.DRAFT)
    scheduled = sum(1 for p in all_posts if p.status == PostStatus.SCHEDULED)

    _header(f"SOCIAL MEDIA CRM  ·  {brand.brand_name}")

    has_key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    key_status = "✅ API key active" if has_key else "⚠️  No API key (Settings → 9)"
    print(f"\n  Brand    : {brand.brand_name} ({brand.industry})")
    print(f"  Language : {brand.language}   {key_status}")

    print(f"\n  {'POSTS':<26} {'REPORTS'}")
    print(f"  {'─'*26} {'─'*20}")
    print(f"  Total      : {stats['total_posts']:<10}  Research  : {stats['total_research_reports']}")
    print(f"  Drafts     : {drafts:<10}  SEO       : {stats['total_seo_reports']}")
    print(f"  Scheduled  : {scheduled:<10}")
    print(f"  Published  : {stats['published_posts']:<10}")

    upcoming = db.list_posts(status=PostStatus.SCHEDULED)[:3]
    if upcoming:
        _section("UPCOMING POSTS")
        for p in upcoming:
            icon = platform_icon(p.platform)
            print(f"  #{p.id} {icon} {p.platform:<10} {p.scheduled_date_str():<20} {p.short_content(28)}")

    recent = db.get_audit_log(limit=3)
    if recent:
        _section("RECENT ACTIVITY")
        for e in recent:
            ts = e["timestamp"].strftime("%Y-%m-%d %H:%M")
            eid = f"#{e['entity_id']}" if e["entity_id"] else "  "
            print(f"  [{ts}] {e['action']:<14} {e['entity_type']:<12} {eid}  {e['details'][:30]}")


# ── Agent menus ───────────────────────────────────────────────────────────────

@_api_required
def menu_content():
    from agent import ContentAgent
    from content_calendar import ContentCalendar

    _header("CONTENT CREATION AGENT")
    brand = _load_active_brand()
    print(f"\n  Active brand: {brand.brand_name} | {brand.industry} | Lang: {brand.language}")

    topic = input("\n  Topic / Campaign: ").strip()
    if not topic:
        return

    print("  Platforms — Enter = all, or type subset comma-separated:")
    print("  Options: instagram, facebook, tiktok, linkedin")
    plat_in = input("  > ").strip()
    platforms = [p.strip() for p in plat_in.split(",")] if plat_in else None

    print()
    try:
        agent = ContentAgent(brand_voice=brand)
        result = agent.generate(topic=topic, platforms=platforms)
        result.print()
    except ValueError as e:
        print(f"\n  Error: {e}\n")
        return
    except Exception as e:
        print(f"\n  API Error: {e}\n")
        return

    save = input("  Save as drafts to calendar? (Y/n): ").strip().lower()
    if save != "n":
        cal = ContentCalendar(brand_voice=brand)
        saved = cal.save_result(result)
        print(f"  Saved {len(saved)} draft(s) — IDs: {[p.id for p in saved]}")


def menu_calendar():
    import calendar_cli as cli
    from models import PostStatus

    _header("CONTENT CALENDAR")
    choice = _menu([
        ("1", "List all posts"),
        ("2", "List drafts"),
        ("3", "List scheduled"),
        ("4", "View post"),
        ("5", "Schedule a post"),
        ("6", "Mark as published"),
        ("7", "Delete a post"),
        ("8", "Month view"),
        ("0", "Back"),
    ])
    if choice == "1":   cli.cmd_list()
    elif choice == "2": cli.cmd_list(status=PostStatus.DRAFT)
    elif choice == "3": cli.cmd_list(status=PostStatus.SCHEDULED)
    elif choice == "4":
        pid = input("  Post ID: ").strip()
        if pid: cli.cmd_view(int(pid))
    elif choice == "5":
        pid  = input("  Post ID: ").strip()
        when = input("  Date & time (YYYY-MM-DD HH:MM): ").strip()
        if pid and when: cli.cmd_schedule(int(pid), when)
    elif choice == "6":
        pid = input("  Post ID: ").strip()
        if pid: cli.cmd_publish(int(pid))
    elif choice == "7":
        pid = input("  Post ID: ").strip()
        if pid and input(f"  Delete post #{pid}? (y/N): ").strip().lower() == "y":
            cli.cmd_delete(int(pid))
    elif choice == "8":
        from datetime import datetime
        now = datetime.now()
        yr = input(f"  Year  [{now.year}]: ").strip() or str(now.year)
        mo = input(f"  Month [{now.month}]: ").strip() or str(now.month)
        cli.cmd_month(int(yr), int(mo))


@_api_required
def menu_research():
    import research_cli as cli
    _header("MARKET RESEARCH AGENT")
    choice = _menu([
        ("1", "Run new research"),
        ("2", "List past reports"),
        ("3", "View a report"),
        ("0", "Back"),
    ])
    try:
        if choice == "1":   cli.cmd_run()
        elif choice == "2": cli.cmd_list()
        elif choice == "3":
            rid = input("  Report ID: ").strip()
            if rid: cli.cmd_view(int(rid))
    except Exception as e:
        print(f"\n  Error: {e}\n")


@_api_required
def menu_seo():
    import seo_cli as cli
    _header("SEO & HASHTAG AGENT")
    choice = _menu([
        ("1", "Run new SEO analysis"),
        ("2", "List past reports"),
        ("3", "View a report"),
        ("4", "Copy hashtags (ready to paste)"),
        ("0", "Back"),
    ])
    try:
        if choice == "1":   cli.cmd_run()
        elif choice == "2": cli.cmd_list()
        elif choice == "3":
            rid = input("  Report ID: ").strip()
            if rid: cli.cmd_view(int(rid))
        elif choice == "4":
            rid = input("  Report ID: ").strip()
            if rid: cli.cmd_hashtags(int(rid))
    except Exception as e:
        print(f"\n  Error: {e}\n")


def menu_security():
    import security_cli as cli
    _header("SECURITY & AUDIT AGENT")
    choice = _menu([
        ("1", "Full security report"),
        ("2", "Scan all draft posts"),
        ("3", "Scan a specific post"),
        ("4", "View audit log"),
        ("0", "Back"),
    ])
    if choice == "1":   cli.cmd_report()
    elif choice == "2": cli.cmd_scan()
    elif choice == "3":
        pid = input("  Post ID: ").strip()
        if pid: cli.cmd_scan(int(pid))
    elif choice == "4":
        n = input("  How many entries? [50]: ").strip()
        cli.cmd_log(int(n) if n else 50)


@_api_required
def menu_analytics():
    import analytics_cli as cli
    _header("ANALYTICS AGENT")
    choice = _menu([
        ("1", "Full analytics report"),
        ("2", "Record metrics for a post"),
        ("3", "Top posts by engagement"),
        ("4", "Platform comparison"),
        ("0", "Back"),
    ])
    try:
        if choice == "1":   cli.cmd_report()
        elif choice == "2": cli.cmd_record_interactive()
        elif choice == "3": cli.cmd_top()
        elif choice == "4": cli.cmd_platforms()
    except Exception as e:
        print(f"\n  Error: {e}\n")


@_api_required
def menu_planner():
    import planner_cli as cli
    _header("FEATURE PLANNER")
    choice = _menu([
        ("1", "Plan a new feature"),
        ("2", "List saved plans"),
        ("3", "View a plan"),
        ("4", "Export plan to JSON"),
        ("0", "Back"),
    ])
    try:
        if choice == "1":   cli.cmd_plan()
        elif choice == "2": cli.cmd_list()
        elif choice == "3":
            rid = input("  Plan ID: ").strip()
            if rid: cli.cmd_view(int(rid))
        elif choice == "4":
            rid = input("  Plan ID: ").strip()
            if rid: cli.cmd_export(int(rid))
    except Exception as e:
        print(f"\n  Error: {e}\n")


def menu_settings():
    _header("SETTINGS")
    choice = _menu([
        ("1", "Configure brand voice"),
        ("2", "View current brand"),
        ("3", "Set API key (show instructions)"),
        ("0", "Back"),
    ])
    if choice == "1":   _configure_brand()
    elif choice == "2": _view_brand()
    elif choice == "3": _api_key_instructions()


def _view_brand():
    brand = _load_active_brand()
    print(f"\n  Brand name      : {brand.brand_name}")
    print(f"  Industry        : {brand.industry}")
    print(f"  Tone            : {brand.tone}")
    print(f"  Target audience : {brand.target_audience}")
    print(f"  Core values     : {', '.join(brand.key_values)}")
    print(f"  Language        : {brand.language}")
    print(f"  Avoid           : {', '.join(brand.avoid) or '—'}")


def _configure_brand():
    print("\n  Configure Brand Voice")
    print("  Press Enter to keep the current value.\n")
    current = _load_active_brand()

    def _ask(prompt, current_val):
        val = input(f"  {prompt} [{current_val}]: ").strip()
        return val if val else current_val

    brand_name = _ask("Brand name",      current.brand_name)
    industry   = _ask("Industry",        current.industry)
    tone       = _ask("Tone",            current.tone)
    audience   = _ask("Target audience", current.target_audience)
    language   = _ask("Language",        current.language)

    print(f"  Core values [{', '.join(current.key_values)}]:")
    vals_in = input("  New values (comma-separated, Enter to keep): ").strip()
    key_values = [v.strip() for v in vals_in.split(",")] if vals_in else current.key_values

    print(f"  Avoid [{', '.join(current.avoid) or '—'}]:")
    avoid_in = input("  New list (comma-separated, Enter to keep): ").strip()
    avoid = [v.strip() for v in avoid_in.split(",")] if avoid_in else current.avoid

    brand = BrandVoice(
        brand_name=brand_name,
        industry=industry,
        tone=tone,
        target_audience=audience,
        key_values=key_values,
        language=language,
        avoid=avoid,
    )
    db.save_brand(brand)
    db.log_action("system", "brand_updated", f"Brand updated: {brand_name}")
    print(f"\n  ✅ Brand '{brand_name}' saved.")


def _api_key_instructions():
    print(f"\n  How to set your Anthropic API key:")
    print(f"  ─────────────────────────────────────")
    print(f"  1. Get your key at: https://console.anthropic.com/")
    print(f"  2. Open the file:   content_agent/.env")
    print(f"     (copy from .env.example if it doesn't exist)")
    print(f"  3. Add this line:   ANTHROPIC_API_KEY=sk-ant-...")
    print(f"  4. Restart the CRM: python crm.py")


# ── Main loop ─────────────────────────────────────────────────────────────────

MAIN_MENU = [
    ("1", "📝  Content Creation    — generate posts for all platforms"),
    ("2", "📅  Content Calendar    — schedule and manage posts"),
    ("3", "🔍  Market Research     — trends, competitors, content ideas"),
    ("4", "🏷️   SEO & Hashtags      — optimize discoverability"),
    ("5", "🔒  Security & Audit    — scan content, view activity log"),
    ("6", "📊  Analytics           — track performance & AI insights"),
    ("7", "🗺️   Feature Planner     — plan new features with AI orchestration"),
    ("9", "⚙️   Settings            — brand voice, API key"),
    ("0", "Exit"),
]


def main():
    _check_api_key()
    while True:
        _dashboard()
        choice = _menu(MAIN_MENU)
        if   choice == "1": menu_content()
        elif choice == "2": menu_calendar()
        elif choice == "3": menu_research()
        elif choice == "4": menu_seo()
        elif choice == "5": menu_security()
        elif choice == "6": menu_analytics()
        elif choice == "7": menu_planner()
        elif choice == "9": menu_settings()
        elif choice == "0":
            print("\n  Goodbye.\n")
            sys.exit(0)
        else:
            print("  Unknown option.")

        input("\n  Press Enter to return to main menu...")


if __name__ == "__main__":
    main()
