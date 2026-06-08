"""
Content Calendar CLI — view and manage scheduled posts.

Usage:
    python calendar_cli.py              # interactive menu
    python calendar_cli.py list         # list all posts
    python calendar_cli.py drafts       # list drafts only
    python calendar_cli.py month 2026 6 # view June 2026 calendar
    python calendar_cli.py schedule <id> "2026-06-10 09:00"
    python calendar_cli.py publish <id>
    python calendar_cli.py delete <id>
    python calendar_cli.py view <id>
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
from models import Post, PostStatus
from constants import platform_icon as _icon, status_label as _status_label

db.init_db()


def print_post_row(post: Post):
    icon = _icon(post.platform)
    status = _status_label(post.status.value)
    sched = post.scheduled_date_str()
    print(f"  #{post.id:<4} {icon} {post.platform:<10} {status}  sched:{sched:<18}  {post.short_content(60)}")


def cmd_list(platform: str = None, status: PostStatus = None):
    posts = db.list_posts(platform=platform, status=status)
    if not posts:
        print("  No posts found.")
        return
    print(f"\n  {'ID':<5} {'PLATFORM':<12} {'STATUS':<14} {'SCHEDULED':<20} PREVIEW")
    print("  " + "─" * 80)
    for p in posts:
        print_post_row(p)
    print(f"\n  Total: {len(posts)} post(s)\n")


def cmd_view(post_id: int):
    post = db.get_post(post_id)
    if not post:
        print(f"  Post #{post_id} not found.")
        return
    print(f"\n{'='*60}")
    print(f"  Post #{post.id} — {_icon(post.platform)} {post.platform.upper()}")
    print(f"{'='*60}")
    print(f"  Topic     : {post.topic}")
    print(f"  Brand     : {post.brand_name}")
    print(f"  Status    : {post.status.value}")
    print(f"  Created   : {post.created_at.strftime('%Y-%m-%d %H:%M')}")
    print(f"  Scheduled : {post.scheduled_date_str()}")
    if post.published_at:
        print(f"  Published : {post.published_at.strftime('%Y-%m-%d %H:%M')}")
    print(f"\n--- CONTENT ---\n")
    print(post.content)
    print(f"\n{'='*60}\n")


def cmd_schedule(post_id: int, when_str: str):
    try:
        when = datetime.strptime(when_str, "%Y-%m-%d %H:%M")
    except ValueError:
        print("  Invalid date format. Use: YYYY-MM-DD HH:MM  (e.g. 2026-06-10 09:00)")
        return
    post = db.schedule_post(post_id, when)
    if not post:
        print(f"  Post #{post_id} not found.")
        return
    print(f"  Scheduled post #{post_id} for {when.strftime('%Y-%m-%d %H:%M')}")


def cmd_publish(post_id: int):
    post = db.update_status(post_id, PostStatus.PUBLISHED, published_at=datetime.now())
    if not post:
        print(f"  Post #{post_id} not found.")
        return
    print(f"  Marked post #{post_id} as PUBLISHED.")


def cmd_delete(post_id: int):
    ok = db.delete_post(post_id)
    if ok:
        print(f"  Deleted post #{post_id}.")
    else:
        print(f"  Post #{post_id} not found.")


def cmd_month(year: int, month: int):
    import calendar as cal_mod  # stdlib calendar
    cal = db.posts_by_month(year, month)
    month_name = datetime(year, month, 1).strftime("%B %Y")
    print(f"\n  Content Calendar — {month_name}")
    print("  " + "─" * 60)

    _, days_in_month = cal_mod.monthrange(year, month)
    has_any = False
    for day in range(1, days_in_month + 1):
        key = f"{year:04d}-{month:02d}-{day:02d}"
        posts = cal.get(key, [])
        if posts:
            has_any = True
            print(f"\n  📅 {key}")
            for p in posts:
                icon = _icon(p.platform)
                status = _status_label(p.status)
                print(f"     #{p.id} {icon} {p.platform:<10} {status}  {p.short_content(45)}")

    if not has_any:
        print(f"\n  No scheduled posts for {month_name}.")
    print()


def interactive_menu():
    print("\n  Social Media Content Calendar")
    print("  " + "─" * 40)
    print("  1. List all posts")
    print("  2. List drafts")
    print("  3. List scheduled")
    print("  4. View post by ID")
    print("  5. Schedule a post")
    print("  6. Mark post as published")
    print("  7. Delete a post")
    print("  8. Month view")
    print("  0. Exit")
    print()
    choice = input("  Choose: ").strip()

    if choice == "1":
        cmd_list()
    elif choice == "2":
        cmd_list(status=PostStatus.DRAFT)
    elif choice == "3":
        cmd_list(status=PostStatus.SCHEDULED)
    elif choice == "4":
        pid = input("  Post ID: ").strip()
        cmd_view(int(pid))
    elif choice == "5":
        pid = input("  Post ID: ").strip()
        when = input("  Date & time (YYYY-MM-DD HH:MM): ").strip()
        cmd_schedule(int(pid), when)
    elif choice == "6":
        pid = input("  Post ID: ").strip()
        cmd_publish(int(pid))
    elif choice == "7":
        pid = input("  Post ID: ").strip()
        confirm = input(f"  Delete post #{pid}? (y/N): ").strip().lower()
        if confirm == "y":
            cmd_delete(int(pid))
    elif choice == "8":
        now = datetime.now()
        yr = input(f"  Year [{now.year}]: ").strip() or str(now.year)
        mo = input(f"  Month [{now.month}]: ").strip() or str(now.month)
        cmd_month(int(yr), int(mo))
    elif choice == "0":
        sys.exit(0)
    else:
        print("  Unknown option.")


def main():
    args = sys.argv[1:]

    if not args:
        while True:
            interactive_menu()
        return

    cmd = args[0].lower()

    if cmd == "list":
        platform = args[1] if len(args) > 1 else None
        cmd_list(platform=platform)
    elif cmd == "drafts":
        cmd_list(status=PostStatus.DRAFT)
    elif cmd == "scheduled":
        cmd_list(status=PostStatus.SCHEDULED)
    elif cmd == "view" and len(args) > 1:
        cmd_view(int(args[1]))
    elif cmd == "schedule" and len(args) > 2:
        cmd_schedule(int(args[1]), args[2])
    elif cmd == "publish" and len(args) > 1:
        cmd_publish(int(args[1]))
    elif cmd == "delete" and len(args) > 1:
        cmd_delete(int(args[1]))
    elif cmd == "month" and len(args) > 2:
        cmd_month(int(args[1]), int(args[2]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
