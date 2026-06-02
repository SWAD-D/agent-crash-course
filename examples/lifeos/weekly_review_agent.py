"""
Weekly Review Agent — LifeOS

Critic/refiner loop for personal reflection.

Architecture:
  Reflector (Haiku)  — first-pass: what happened this week per pillar
  Planner   (Opus)   — synthesizes reflection + sets next week's intentions
  Critic    (Haiku)  — scores the plan, flags vagueness or over-commitment
  Loop               — refines up to MAX_REFINEMENTS rounds

Run: python weekly_review_agent.py --data week_data.json
     python weekly_review_agent.py --journal my_week.txt   # freeform text input
"""

import os
import json
import argparse
from pathlib import Path
from datetime import datetime, date
from dotenv import load_dotenv
import anthropic

load_dotenv()

REFLECTOR_MODEL = "claude-haiku-4-5-20251001"
PLANNER_MODEL = "claude-opus-4-8"
CRITIC_MODEL = "claude-haiku-4-5-20251001"
MAX_REFINEMENTS = 2
PILLARS = ["Body", "Mind", "Relationships", "Life Admin"]


def reflect_on_week(client: anthropic.Anthropic, week_data: str) -> str:
    """Reflector: extract what actually happened per pillar."""
    response = client.messages.create(
        model=REFLECTOR_MODEL,
        max_tokens=1024,
        system=(
            "You are a personal reflection assistant. Analyze the week's data and identify:\n"
            "- Wins and completed commitments\n"
            "- Struggles and incomplete items\n"
            "- Patterns or trends\n"
            "Organize by these pillars: Body, Mind, Relationships, Life Admin.\n"
            "Be honest and specific. No fluff."
        ),
        messages=[{"role": "user", "content": f"Week data:\n\n{week_data}"}],
    )
    return response.content[0].text


def plan_next_week(client: anthropic.Anthropic, reflection: str, week_num: int) -> str:
    """Planner: turn reflection into clear, achievable intentions."""
    response = client.messages.create(
        model=PLANNER_MODEL,
        max_tokens=1024,
        system=(
            "You are a life planning assistant using the LifeOS framework. "
            "Create a weekly intention plan with:\n"
            "1. One theme for the week (a word or short phrase)\n"
            "2. Per pillar: 1-2 specific, achievable intentions (not vague goals)\n"
            "3. One thing to STOP doing this week\n"
            "4. One thing to PROTECT (non-negotiable time/habit)\n\n"
            "Pillars: Body, Mind, Relationships, Life Admin. "
            "Be specific and honest. Fewer, clearer intentions beat a long list."
        ),
        messages=[{
            "role": "user",
            "content": f"Week {week_num} reflection:\n\n{reflection}\n\nSet intentions for next week."
        }],
    )
    return response.content[0].text


def critique_plan(client: anthropic.Anthropic, plan: str) -> dict:
    """Critic: evaluate the plan quality. Returns score + feedback."""
    response = client.messages.create(
        model=CRITIC_MODEL,
        max_tokens=512,
        system=(
            "You are a critical reviewer of weekly plans. Evaluate this plan for:\n"
            "- Specificity (are intentions measurable or observable?)\n"
            "- Realism (is this achievable in one week?)\n"
            "- Balance (does it address all pillars proportionally?)\n"
            "- Clarity (would the person know exactly what to do?)\n\n"
            "Return JSON only: {\"score\": 1-10, \"feedback\": str, \"pass\": bool}\n"
            "Pass = true if score >= 7."
        ),
        messages=[{"role": "user", "content": f"Evaluate this weekly plan:\n\n{plan}"}],
    )
    return json.loads(response.content[0].text)


def refine_plan(client: anthropic.Anthropic, plan: str, critique: str) -> str:
    """Planner revises based on critic feedback."""
    response = client.messages.create(
        model=PLANNER_MODEL,
        max_tokens=1024,
        system=(
            "You are a life planning assistant. Revise the weekly plan based on the feedback. "
            "Keep what was good. Fix what was flagged. Don't over-engineer it."
        ),
        messages=[{
            "role": "user",
            "content": f"Original plan:\n\n{plan}\n\nCritic feedback:\n{critique}\n\nRevise the plan."
        }],
    )
    return response.content[0].text


def main():
    parser = argparse.ArgumentParser(description="Weekly review agent for LifeOS")
    parser.add_argument("--data", help="Path to week_data.json")
    parser.add_argument("--journal", help="Path to freeform journal/notes text file")
    parser.add_argument("--week", type=int, default=datetime.now().isocalendar()[1],
                        help="Week number (default: current week)")
    parser.add_argument("--output", help="Output file path")
    args = parser.parse_args()

    if not args.data and not args.journal:
        parser.error("Provide either --data or --journal")

    if args.data:
        week_data = json.dumps(json.loads(Path(args.data).read_text()), indent=2)
    else:
        week_data = Path(args.journal).read_text()

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    print(f"[1/3] Reflecting on week {args.week}...")
    reflection = reflect_on_week(client, week_data)

    print(f"[2/3] Planning next week...")
    plan = plan_next_week(client, reflection, args.week)

    # Critic/refiner loop
    for i in range(MAX_REFINEMENTS):
        print(f"[3/3] Critic review (round {i + 1}/{MAX_REFINEMENTS})...")
        critique = critique_plan(client, plan)
        print(f"      Score: {critique['score']}/10 — {critique['feedback'][:80]}...")

        if critique["pass"]:
            print(f"      Plan approved.")
            break
        if i < MAX_REFINEMENTS - 1:
            print(f"      Refining...")
            plan = refine_plan(client, plan, critique["feedback"])

    # Assemble final document
    iso_week = f"{datetime.now().year}-W{args.week:02d}"
    output_path = args.output or f"weekly_review_{iso_week}.md"

    doc = (
        f"# Weekly Review — {iso_week}\n"
        f"*Generated {datetime.now().strftime('%B %-d, %Y')}*\n\n"
        f"## Reflection\n\n{reflection}\n\n"
        f"---\n\n"
        f"## Next Week Intentions\n\n{plan}\n"
    )

    Path(output_path).write_text(doc)
    print(f"\nWeekly review saved to {output_path}")


if __name__ == "__main__":
    main()
