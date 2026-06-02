"""
Session Recap Agent — D&D Ravenloft

Two-agent chain:
  1. Summarizer (Haiku): extracts key facts from raw notes
  2. Narrator (Opus):    dramatizes into gothic prose

Run: python session_recap_agent.py --notes ./session_12_notes.txt
Output: session_12_recap.md
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import anthropic

load_dotenv()

SUMMARIZER_MODEL = "claude-haiku-4-5-20251001"   # cheap, fast
NARRATOR_MODEL = "claude-opus-4-8"               # best for prose quality


def summarize_raw_notes(client: anthropic.Anthropic, raw_notes: str) -> str:
    """Agent 1: Extract the factual skeleton from raw session notes."""
    response = client.messages.create(
        model=SUMMARIZER_MODEL,
        max_tokens=1024,
        system=(
            "You are a D&D campaign assistant. Extract the key facts from these raw session notes. "
            "Output a clean bullet list: what happened, in order. "
            "Include: locations visited, NPCs encountered, plot revelations, combat outcomes, "
            "items found, decisions made. Be factual, not narrative."
        ),
        messages=[{"role": "user", "content": f"Session notes:\n\n{raw_notes}"}],
    )
    return response.content[0].text


def narrate_session(client: anthropic.Anthropic, facts: str, session_num: int,
                    previous_recap: str = "") -> str:
    """Agent 2: Transform bullet facts into gothic Ravenloft prose."""
    prev_context = f"\n\nFor continuity, here is the previous session's recap:\n{previous_recap}" if previous_recap else ""

    response = client.messages.create(
        model=NARRATOR_MODEL,
        max_tokens=2048,
        system=(
            "You are the narrator of a Ravenloft D&D campaign. Write session recaps in the style "
            "of gothic horror literature — atmospheric, foreboding, rich with detail. "
            "Second person ('The party...') or third person. Never break the tone. "
            "Structure: opening hook, body (what happened), closing cliffhanger or reflection. "
            "Ravenloft themes: despair, hope against darkness, moral ambiguity, the Mists."
        ),
        messages=[{
            "role": "user",
            "content": (
                f"Write the Session {session_num} recap based on these facts:{prev_context}\n\n"
                f"Facts from this session:\n{facts}"
            )
        }],
    )
    return response.content[0].text


def main():
    parser = argparse.ArgumentParser(description="Generate a Ravenloft session recap")
    parser.add_argument("--notes", required=True, help="Path to raw session notes file")
    parser.add_argument("--session", type=int, default=1, help="Session number")
    parser.add_argument("--previous", help="Path to previous session's recap (for continuity)")
    parser.add_argument("--output", help="Output file path (default: session_N_recap.md)")
    args = parser.parse_args()

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    raw_notes = Path(args.notes).read_text()
    previous_recap = Path(args.previous).read_text() if args.previous else ""

    print(f"[1/2] Summarizing session {args.session} notes...", file=sys.stderr)
    facts = summarize_raw_notes(client, raw_notes)

    print(f"[2/2] Narrating in gothic prose...", file=sys.stderr)
    recap = narrate_session(client, facts, args.session, previous_recap)

    output_path = args.output or f"session_{args.session}_recap.md"
    header = f"# Session {args.session} Recap\n*{datetime.now().strftime('%B %-d, %Y')}*\n\n"
    Path(output_path).write_text(header + recap)

    print(f"Recap saved to {output_path}", file=sys.stderr)
    print(recap)


if __name__ == "__main__":
    main()
