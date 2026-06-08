"""
Feature Planner CLI — run standalone or via crm.py
Usage: python planner_cli.py
"""
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import database as db
from brand_voice import DEFAULT_BRAND_VOICE
from planner_agent import PlannerAgent
from planner_report import PlannerReport


W = 64


def _header(title: str):
    print(f"\n{'═'*W}")
    print(f"  {title}")
    print(f"{'═'*W}")


def _load_brand():
    data = db.load_brand()
    if not data:
        return DEFAULT_BRAND_VOICE
    from brand_voice import BrandVoice
    return BrandVoice(**{k: v for k, v in data.items() if k != "id" and k != "updated_at"})


def cmd_plan(run_sub_agents: bool = True):
    _header("PLANNER — New Feature")
    brand = _load_brand()

    print(f"\n  Active brand: {brand.brand_name} | {brand.industry}")
    print(f"\n  Describe the feature you want to build.")
    print(f"  (e.g. 'סוכן לניהול קמפיינים עם תקציב ולו\"ז', 'הוספת תמיכה ב-Twitter/X')\n")
    feature = input("  Feature description: ").strip()
    if not feature:
        print("  Cancelled.")
        return

    print(f"\n  Run sub-agents for context? (Research + SEO + Security baseline)")
    sub = input("  Run agents? (Y/n): ").strip().lower()
    run_sub_agents = sub != "n"

    print()
    try:
        agent = PlannerAgent()
        report = agent.plan(
            feature_description=feature,
            industry=brand.industry,
            target_audience=brand.target_audience,
            brand_name=brand.brand_name,
            language=brand.language,
            run_sub_agents=run_sub_agents,
        )
    except Exception as e:
        print(f"\n  Error: {e}\n")
        return

    report.print()

    save = input("  Save plan to database? (Y/n): ").strip().lower()
    if save != "n":
        report_id = db.insert_planner_report(report)
        report.id = report_id
        db.log_action("planner", "plan_created", f"Plan: {report.feature_name}", entity_id=report_id)
        print(f"  ✅ Plan saved — ID #{report_id}")


def cmd_list():
    _header("SAVED PLANS")
    reports = db.list_planner_reports()
    if not reports:
        print("\n  No plans saved yet. Run a plan first.\n")
        return
    print(f"\n  {'ID':<4} {'Feature':<35} {'Complexity':<10} {'Date'}")
    print(f"  {'─'*4} {'─'*35} {'─'*10} {'─'*16}")
    for r in reports:
        complexity_icon = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(r["complexity"], "⚪")
        date = r["created_at"][:16] if r["created_at"] else "—"
        print(f"  {r['id']:<4} {r['feature_name'][:34]:<35} {complexity_icon} {r['complexity']:<8} {date}")


def cmd_view(report_id: int):
    data = db.get_planner_report(report_id)
    if not data:
        print(f"\n  Plan #{report_id} not found.\n")
        return

    from planner_report import PlanPhase, AgentTask
    phases = [PlanPhase(**p) for p in data.get("phases", [])]
    agent_tasks = [AgentTask(**t) for t in data.get("agent_tasks", [])]

    report = PlannerReport(
        id=data["id"],
        feature_name=data["feature_name"],
        objective=data["objective"],
        complexity=data["complexity"],
        phases=phases,
        agent_tasks=agent_tasks,
        files_to_create=data.get("files_to_create", []),
        files_to_modify=data.get("files_to_modify", []),
        db_changes=data.get("db_changes", []),
        security_notes=data.get("security_notes", []),
        success_criteria=data.get("success_criteria", []),
        summary=data["summary"],
        created_at=data["created_at"],
    )
    report.print()


def cmd_export(report_id: int):
    data = db.get_planner_report(report_id)
    if not data:
        print(f"\n  Plan #{report_id} not found.\n")
        return
    filename = f"plan_{report_id}_{data['feature_name'][:20].replace(' ', '_')}.json"
    path = Path(__file__).parent / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n  ✅ Exported to: {path}\n")


def interactive_menu():
    _header("FEATURE PLANNER")
    print("\n  1. Create new feature plan")
    print("  2. List saved plans")
    print("  3. View a plan")
    print("  4. Export plan to JSON")
    print("  0. Back")

    choice = input("\n  Choose: ").strip()
    if choice == "1":
        cmd_plan()
    elif choice == "2":
        cmd_list()
    elif choice == "3":
        rid = input("  Plan ID: ").strip()
        if rid:
            cmd_view(int(rid))
    elif choice == "4":
        rid = input("  Plan ID: ").strip()
        if rid:
            cmd_export(int(rid))


if __name__ == "__main__":
    db.init_db()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("\n  ⚠️  ANTHROPIC_API_KEY not set. Add it to content_agent/.env\n")
        sys.exit(1)
    interactive_menu()
