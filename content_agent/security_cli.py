"""
Security & Audit Agent CLI.

Usage:
    python security_cli.py                  # interactive mode
    python security_cli.py report           # full security report
    python security_cli.py scan             # scan all draft posts
    python security_cli.py scan <post_id>   # scan a single post
    python security_cli.py log              # view audit log (last 50)
    python security_cli.py log <n>          # view last N audit entries
"""
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import database as db
from security_agent import SecurityAgent
from security_report import AlertSeverity

db.init_db()

SEVERITY_ORDER = [AlertSeverity.CRITICAL, AlertSeverity.HIGH, AlertSeverity.MEDIUM, AlertSeverity.LOW]


def cmd_report():
    agent = SecurityAgent()
    print("\n  Generating security report...", end=" ", flush=True)
    report = agent.generate_report()
    print("done")
    report.print()


def cmd_scan(post_id: int = None):
    agent = SecurityAgent()
    if post_id:
        print(f"\n  Scanning post #{post_id}...")
        alerts = agent.scan_post(post_id)
    else:
        print("\n  Scanning all draft posts...")
        alerts = agent.scan_all_drafts()

    if not alerts:
        print("  ✅ No sensitive data found.\n")
        return

    # Sort by severity
    alerts.sort(key=lambda a: SEVERITY_ORDER.index(a.severity))
    print(f"\n  Found {len(alerts)} alert(s):\n")
    for alert in alerts:
        print(alert.display())
        print()


def cmd_log(limit: int = 50):
    entries = db.get_audit_log(limit=limit)
    if not entries:
        print("\n  Audit log is empty.\n")
        return

    print(f"\n  AUDIT LOG — last {len(entries)} entries")
    print("  " + "─" * 72)
    print(f"  {'TIMESTAMP':<22} {'ACTOR':<10} {'ACTION':<14} {'TYPE':<18} {'ID':<6} DETAILS")
    print("  " + "─" * 72)
    for e in entries:
        ts = e["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        eid = f"#{e['entity_id']}" if e["entity_id"] else "—"
        print(f"  {ts:<22} {e['actor']:<10} {e['action']:<14} {e['entity_type']:<18} {eid:<6} {e['details']}")
    print()


def interactive_menu():
    print("\n  Security & Audit Agent")
    print("  " + "─" * 30)
    print("  1. Full security report")
    print("  2. Scan all draft posts")
    print("  3. Scan a specific post")
    print("  4. View audit log")
    print("  0. Exit")
    choice = input("\n  Choose: ").strip()

    if choice == "1":
        cmd_report()
    elif choice == "2":
        cmd_scan()
    elif choice == "3":
        pid = input("  Post ID: ").strip()
        cmd_scan(int(pid))
    elif choice == "4":
        n = input("  How many entries? [50]: ").strip()
        cmd_log(int(n) if n else 50)
    elif choice == "0":
        sys.exit(0)


def main():
    args = sys.argv[1:]

    if not args:
        while True:
            interactive_menu()
        return

    cmd = args[0].lower()
    if cmd == "report":
        cmd_report()
    elif cmd == "scan":
        post_id = int(args[1]) if len(args) > 1 else None
        cmd_scan(post_id)
    elif cmd == "log":
        limit = int(args[1]) if len(args) > 1 else 50
        cmd_log(limit)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
