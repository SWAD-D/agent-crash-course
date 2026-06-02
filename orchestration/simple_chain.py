"""
Pattern: Sequential Chain

A → B → C — each step's output is the next step's input.

Demo task: raw notes → structured JSON → formatted report
This is the simplest agentic pattern. Use it when the steps are fixed and known.
"""

import os
from dotenv import load_dotenv
import anthropic

load_dotenv()

RAW_NOTES = """
met with sarah today. she wants to move forward on the partnership.
budget is 50k. needs legal review first. timeline is q3.
also jake from sales said the demo went well with acme corp.
follow up next tuesday.
"""


def step_extract(client: anthropic.Anthropic, raw: str) -> dict:
    """Step A: Extract structured data from raw text."""
    import json
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{
            "role": "user",
            "content": (
                f"Extract action items and decisions from these notes. "
                f"Return JSON: {{\"decisions\": [...], \"action_items\": [...], "
                f"\"people\": [...], \"deadlines\": [...]}}\n\nNotes: {raw}"
            )
        }],
    )
    return json.loads(response.content[0].text)


def step_prioritize(client: anthropic.Anthropic, structured: dict) -> str:
    """Step B: Prioritize the extracted data."""
    import json
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{
            "role": "user",
            "content": (
                f"Prioritize these action items. "
                f"Label each: urgent/high/medium/low. "
                f"Return JSON with 'prioritized' array.\n\n{json.dumps(structured, indent=2)}"
            )
        }],
    )
    return response.content[0].text


def step_format_report(client: anthropic.Anthropic, prioritized: str) -> str:
    """Step C: Format as a clean markdown report."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{
            "role": "user",
            "content": (
                f"Format this as a clean markdown meeting summary. "
                f"Sections: ## Decisions, ## Action Items (by priority), ## People + Follow-ups.\n\n"
                f"{prioritized}"
            )
        }],
    )
    return response.content[0].text


def main():
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    print("Step A: Extracting structure...")
    structured = step_extract(client, RAW_NOTES)
    print(f"  → {len(structured.get('action_items', []))} action items found")

    print("Step B: Prioritizing...")
    prioritized = step_prioritize(client, structured)

    print("Step C: Formatting report...")
    report = step_format_report(client, prioritized)

    print("\n" + "="*60)
    print(report)


if __name__ == "__main__":
    main()
