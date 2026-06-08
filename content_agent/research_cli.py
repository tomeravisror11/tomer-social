"""
Market Research Agent CLI.

Usage:
    python research_cli.py                         # interactive mode
    python research_cli.py run                     # run a new research session
    python research_cli.py list                    # list past reports
    python research_cli.py view <id>               # view a saved report
"""
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import database as db
from research_agent import ResearchAgent
from research_report import ResearchReport, TrendInsight, ContentIdea, PlatformStrategy
from datetime import datetime

db.init_db()

PLATFORMS = ["instagram", "facebook", "tiktok", "linkedin"]


def cmd_run():
    print("\n  Market Research Agent")
    print("  " + "─" * 40)

    industry = input("  Industry (e.g. ספורט ואופנה): ").strip()
    topic = input("  Research topic (e.g. קמפיין קיץ): ").strip()
    audience = input("  Target audience (e.g. גברים ונשים 18-35): ").strip()

    print(f"  Platforms {PLATFORMS} — press Enter to use all, or type subset (comma-separated): ", end="")
    plat_input = input().strip()
    platforms = [p.strip() for p in plat_input.split(",")] if plat_input else PLATFORMS

    comp_input = input("  Competitors (comma-separated, or Enter to skip): ").strip()
    competitors = [c.strip() for c in comp_input.split(",")] if comp_input else []

    lang = input("  Language [Hebrew]: ").strip() or "Hebrew"

    if not industry or not topic or not audience:
        print("  Industry, topic, and audience are required.")
        return

    agent = ResearchAgent()
    report = agent.research(
        industry=industry,
        topic=topic,
        target_audience=audience,
        platforms=platforms,
        competitors=competitors,
        language=lang,
    )
    report.print()

    report_id = db.insert_research_report(report)
    print(f"  Report saved (ID: #{report_id}). View later with: python research_cli.py view {report_id}\n")


def cmd_list():
    reports = db.list_research_reports()
    if not reports:
        print("\n  No research reports yet. Run: python research_cli.py run\n")
        return
    print(f"\n  {'ID':<5} {'INDUSTRY':<20} {'TOPIC':<30} DATE")
    print("  " + "─" * 72)
    for r in reports:
        dt = datetime.fromisoformat(r["created_at"]).strftime("%Y-%m-%d %H:%M")
        print(f"  #{r['id']:<4} {r['industry']:<20} {r['topic']:<30} {dt}")
    print()


def cmd_view(report_id: int):
    data = db.get_research_report(report_id)
    if not data:
        print(f"  Report #{report_id} not found.")
        return

    trends = [TrendInsight(**t) for t in data["trends"]]
    ideas = [ContentIdea(**i) for i in data["content_ideas"]]
    strategies = [PlatformStrategy(**s) for s in data["platform_strategies"]]

    report = ResearchReport(
        id=data["id"],
        industry=data["industry"],
        topic=data["topic"],
        target_audience=data["target_audience"],
        competitors=data["competitors"],
        platforms=data["platforms"],
        trends=trends,
        content_ideas=ideas,
        platform_strategies=strategies,
        summary=data["summary"],
        created_at=data["created_at"],
    )
    report.print()


def interactive_menu():
    print("\n  Market Research Agent")
    print("  " + "─" * 30)
    print("  1. Run new research")
    print("  2. List past reports")
    print("  3. View report by ID")
    print("  0. Exit")
    choice = input("\n  Choose: ").strip()

    if choice == "1":
        cmd_run()
    elif choice == "2":
        cmd_list()
    elif choice == "3":
        rid = input("  Report ID: ").strip()
        cmd_view(int(rid))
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
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
