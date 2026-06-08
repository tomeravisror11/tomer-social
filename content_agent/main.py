"""
Social Media Content Agent — entry point.

Usage:
    python main.py
    python main.py --topic "קמפיין הנחת קיץ על נעלי ספורט" --platforms instagram tiktok
"""
import argparse
import sys
from pathlib import Path

# Load .env if python-dotenv is installed
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

from brand_voice import BrandVoice, DEFAULT_BRAND_VOICE
from agent import ContentAgent
from content_calendar import ContentCalendar


EXAMPLE_BRAND = BrandVoice(
    brand_name="SportZone",
    industry="ספורט ואופנה",
    tone="energetic, motivating, and bold",
    target_audience="גברים ונשים בגילאי 18-35 שאוהבים ספורט ואורח חיים פעיל",
    key_values=["ביצועים", "איכות", "חיים פעילים"],
    language="Hebrew",
    avoid=["מחירים מתחרים", "הבטחות לא מציאותיות"],
)


def parse_args():
    parser = argparse.ArgumentParser(description="Social Media Content Agent")
    parser.add_argument(
        "--topic",
        type=str,
        default=None,
        help="Topic or campaign description",
    )
    parser.add_argument(
        "--platforms",
        nargs="+",
        choices=["instagram", "facebook", "tiktok", "linkedin"],
        default=["instagram", "facebook", "tiktok", "linkedin"],
        help="Platforms to generate content for",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    topic = args.topic
    if not topic:
        print("\nSocial Media Content Agent")
        print("─" * 40)
        topic = input("Enter topic/campaign (e.g. 'קמפיין הנחת קיץ על נעלי ספורט'): ").strip()
        if not topic:
            print("No topic provided. Exiting.")
            sys.exit(1)

    print(f"\nGenerating content for: {topic}")
    print(f"Platforms: {', '.join(args.platforms)}\n")

    agent = ContentAgent(brand_voice=EXAMPLE_BRAND)
    result = agent.generate(topic=topic, platforms=args.platforms)
    result.print()

    cal = ContentCalendar(brand_voice=EXAMPLE_BRAND)
    saved = cal.save_result(result)
    print(f"Saved {len(saved)} post(s) as drafts (IDs: {[p.id for p in saved]})")
    print("Run 'python calendar_cli.py' to view and manage your content calendar.")


if __name__ == "__main__":
    main()
