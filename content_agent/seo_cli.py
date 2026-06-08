"""
SEO & Hashtag Agent CLI.

Usage:
    python seo_cli.py                   # interactive mode
    python seo_cli.py run               # run a new SEO analysis
    python seo_cli.py list              # list past reports
    python seo_cli.py view <id>         # view a saved report
    python seo_cli.py hashtags <id>     # print only hashtags (ready to copy-paste)
"""
import sys
from datetime import datetime
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import database as db
from seo_agent import SEOAgent
from seo_report import SEOReport, HashtagSet, SEORecommendation

db.init_db()

PLATFORMS = ["instagram", "facebook", "tiktok", "linkedin"]


def cmd_run():
    print("\n  SEO & Hashtag Agent")
    print("  " + "─" * 40)

    topic = input("  Topic (e.g. קמפיין קיץ נעלי ספורט): ").strip()
    industry = input("  Industry (e.g. ספורט ואופנה): ").strip()

    print(f"  Platforms {PLATFORMS} — Enter for all, or type subset (comma-separated): ", end="")
    plat_input = input().strip()
    platforms = [p.strip() for p in plat_input.split(",")] if plat_input else PLATFORMS

    sample = input("  Paste existing content to optimize (or Enter to skip):\n  > ").strip()
    lang = input("  Language [Hebrew]: ").strip() or "Hebrew"

    if not topic or not industry:
        print("  Topic and industry are required.")
        return

    agent = SEOAgent()
    report = agent.analyze(
        topic=topic,
        industry=industry,
        platforms=platforms,
        content_sample=sample or None,
        language=lang,
    )
    report.print()

    report_id = db.insert_seo_report(report)
    print(f"  Report saved (ID: #{report_id}).")
    print(f"  Copy hashtags: python seo_cli.py hashtags {report_id}\n")


def cmd_list():
    reports = db.list_seo_reports()
    if not reports:
        print("\n  No SEO reports yet. Run: python seo_cli.py run\n")
        return
    print(f"\n  {'ID':<5} {'TOPIC':<35} {'INDUSTRY':<20} DATE")
    print("  " + "─" * 72)
    for r in reports:
        dt = datetime.fromisoformat(r["created_at"]).strftime("%Y-%m-%d %H:%M")
        print(f"  #{r['id']:<4} {r['topic']:<35} {r['industry']:<20} {dt}")
    print()


def _load_report(report_id: int):
    data = db.get_seo_report(report_id)
    if not data:
        return None
    return SEOReport(
        id=data["id"],
        topic=data["topic"],
        industry=data["industry"],
        platforms=data["platforms"],
        hashtag_sets=[HashtagSet(**h) for h in data["hashtag_sets"]],
        seo_recommendations=[SEORecommendation(**r) for r in data["seo_recommendations"]],
        trending_keywords=data["trending_keywords"],
        summary=data["summary"],
        created_at=data["created_at"],
    )


def cmd_view(report_id: int):
    report = _load_report(report_id)
    if not report:
        print(f"  Report #{report_id} not found.")
        return
    report.print()


def cmd_hashtags(report_id: int):
    """Print hashtags per platform — ready to copy-paste into posts."""
    report = _load_report(report_id)
    if not report:
        print(f"  Report #{report_id} not found.")
        return

    icons = {"instagram": "📸", "facebook": "📘", "tiktok": "🎵", "linkedin": "💼"}
    print(f"\n  Hashtags from report #{report_id} — {report.topic}")
    print("  " + "─" * 50)
    for hs in report.hashtag_sets:
        icon = icons.get(hs.platform, "🌐")
        print(f"\n  {icon} {hs.platform.upper()} ({hs.recommended_mix})")
        print(f"  {hs.formatted()}")
    print()


def interactive_menu():
    print("\n  SEO & Hashtag Agent")
    print("  " + "─" * 30)
    print("  1. Run new SEO analysis")
    print("  2. List past reports")
    print("  3. View report by ID")
    print("  4. Copy hashtags from report")
    print("  0. Exit")
    choice = input("\n  Choose: ").strip()

    if choice == "1":
        cmd_run()
    elif choice == "2":
        cmd_list()
    elif choice == "3":
        rid = input("  Report ID: ").strip()
        cmd_view(int(rid))
    elif choice == "4":
        rid = input("  Report ID: ").strip()
        cmd_hashtags(int(rid))
    elif choice == "0":
        sys.exit(0)


def main():
    args = sys.argv[1:]

    if not args:
        while True:
            interactive_menu()
        return

    cmd = args[0].lower()
    if cmd == "run":
        cmd_run()
    elif cmd == "list":
        cmd_list()
    elif cmd == "view" and len(args) > 1:
        cmd_view(int(args[1]))
    elif cmd == "hashtags" and len(args) > 1:
        cmd_hashtags(int(args[1]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
