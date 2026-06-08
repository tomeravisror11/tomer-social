"""
Analytics Agent CLI.

Usage:
    python analytics_cli.py                             # interactive mode
    python analytics_cli.py report                      # full analytics report
    python analytics_cli.py record <post_id>            # record metrics for a post
    python analytics_cli.py record <post_id> --views 1200 --likes 80 --comments 12 --shares 5 --saves 30 --clicks 45
    python analytics_cli.py top                         # top 5 posts by engagement
    python analytics_cli.py platforms                   # platform comparison table
"""
import argparse
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import database as db
from analytics_agent import AnalyticsAgent
from analytics_report import PostMetrics

db.init_db()


def cmd_report(language: str = "Hebrew"):
    agent = AnalyticsAgent()
    print("\n  Generating analytics report...")
    report = agent.generate_report(language=language)
    report.print()


def cmd_record(post_id: int, views: int, likes: int, comments: int, shares: int, saves: int, clicks: int):
    post = db.get_post(post_id)
    if not post:
        print(f"  Post #{post_id} not found.")
        return
    agent = AnalyticsAgent()
    agent.record_metrics(post_id, views=views, likes=likes, comments=comments,
                         shares=shares, saves=saves, clicks=clicks)
    print(f"  Saved metrics for post #{post_id} ({post.platform} — {post.topic[:40]})")


def cmd_record_interactive():
    print("\n  Record Post Metrics")
    print("  " + "─" * 40)
    pid = input("  Post ID: ").strip()
    if not pid:
        return
    post = db.get_post(int(pid))
    if not post:
        print(f"  Post #{pid} not found.")
        return
    print(f"  Platform: {post.platform}  |  Topic: {post.topic[:50]}")

    def _int(prompt, default=0):
        val = input(f"  {prompt} [{default}]: ").strip()
        return int(val) if val else default

    views    = _int("Views")
    likes    = _int("Likes")
    comments = _int("Comments")
    shares   = _int("Shares")
    saves    = _int("Saves")
    clicks   = _int("Clicks")

    agent = AnalyticsAgent()
    agent.record_metrics(int(pid), views=views, likes=likes, comments=comments,
                         shares=shares, saves=saves, clicks=clicks)
    print(f"  ✅ Metrics saved for post #{pid}.")


def cmd_top(n: int = 5):
    rows = db.get_all_metrics()
    if not rows:
        print("\n  No metrics recorded yet. Use 'record' to add data.\n")
        return

    icons = {"instagram": "📸", "facebook": "📘", "tiktok": "🎵", "linkedin": "💼"}
    metrics = [
        PostMetrics(
            id=r["id"], post_id=r["post_id"], platform=r["platform"], topic=r["topic"],
            views=r["views"], likes=r["likes"], comments=r["comments"],
            shares=r["shares"], saves=r["saves"], clicks=r["clicks"],
        )
        for r in rows
    ]
    top = sorted(metrics, key=lambda m: m.total_engagement(), reverse=True)[:n]

    print(f"\n  TOP {n} POSTS — by total engagement")
    print("  " + "─" * 64)
    for i, p in enumerate(top, 1):
        icon = icons.get(p.platform, "🌐")
        print(
            f"  {i}. #{p.post_id} {icon} {p.platform:<10} "
            f"eng:{p.engagement_rate():.1f}%  views:{p.views:,}  {p.topic[:35]}"
        )
        print(f"     👍{p.likes}  💬{p.comments}  🔁{p.shares}  🔖{p.saves}  🖱️{p.clicks}")
    print()


def cmd_platforms():
    rows = db.get_metrics_by_platform()
    if not rows:
        print("\n  No metrics recorded yet.\n")
        return

    icons = {"instagram": "📸", "facebook": "📘", "tiktok": "🎵", "linkedin": "💼"}
    print(f"\n  PLATFORM COMPARISON")
    print(f"  {'─'*64}")
    print(f"  {'PLATFORM':<12} {'POSTS':<7} {'VIEWS':<10} {'LIKES':<8} {'COMMENTS':<10} {'SHARES':<8} {'SAVES'}")
    print(f"  {'─'*64}")
    for plat, r in sorted(rows.items(), key=lambda x: x[1]["total_views"] or 0, reverse=True):
        icon = icons.get(plat, "🌐")
        print(
            f"  {icon} {plat:<10} {r['post_count']:<7} {(r['total_views'] or 0):<10,} "
            f"{(r['total_likes'] or 0):<8,} {(r['total_comments'] or 0):<10,} "
            f"{(r['total_shares'] or 0):<8,} {(r['total_saves'] or 0):,}"
        )
    print()


def interactive_menu():
    print("\n  Analytics Agent")
    print("  " + "─" * 30)
    print("  1. Full analytics report")
    print("  2. Record metrics for a post")
    print("  3. Top posts by engagement")
    print("  4. Platform comparison")
    print("  0. Exit")
    choice = input("\n  Choose: ").strip()

    if choice == "1":
        cmd_report()
    elif choice == "2":
        cmd_record_interactive()
    elif choice == "3":
        cmd_top()
    elif choice == "4":
        cmd_platforms()
    elif choice == "0":
        sys.exit(0)


def main():
    if len(sys.argv) == 1:
        while True:
            interactive_menu()
        return

    parser = argparse.ArgumentParser(description="Analytics Agent CLI")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("report", help="Full analytics report")

    rec = sub.add_parser("record", help="Record metrics for a post")
    rec.add_argument("post_id", type=int)
    rec.add_argument("--views",    type=int, default=0)
    rec.add_argument("--likes",    type=int, default=0)
    rec.add_argument("--comments", type=int, default=0)
    rec.add_argument("--shares",   type=int, default=0)
    rec.add_argument("--saves",    type=int, default=0)
    rec.add_argument("--clicks",   type=int, default=0)

    top = sub.add_parser("top", help="Top N posts")
    top.add_argument("--n", type=int, default=5)

    sub.add_parser("platforms", help="Platform comparison")

    args = parser.parse_args()

    if args.cmd == "report":
        cmd_report()
    elif args.cmd == "record":
        cmd_record(args.post_id, args.views, args.likes, args.comments,
                   args.shares, args.saves, args.clicks)
    elif args.cmd == "top":
        cmd_top(args.n)
    elif args.cmd == "platforms":
        cmd_platforms()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
