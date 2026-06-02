"""
NPC Oracle Agent — D&D Ravenloft

Demonstrates the supervisor/worker pattern with persistent file memory.

Architecture:
  Oracle (Opus)   — decides what the NPC knows, will reveal, and how they react
  Voice  (Haiku)  — generates the actual in-character dialogue
  Memory (file)   — persists NPC personality and history across sessions

Usage:
  python npc_oracle_agent.py --npc "Madam Eva" --player-says "What do you know about the vampyr?"
  python npc_oracle_agent.py --npc "Ismark" --player-says "Will you travel with us?"
"""

import os
import json
import argparse
from pathlib import Path
from dotenv import load_dotenv
import anthropic

load_dotenv()

ORACLE_MODEL = "claude-opus-4-8"       # best reasoning for character consistency
VOICE_MODEL = "claude-haiku-4-5-20251001"  # cheap, fast dialogue generation
MEMORY_DIR = Path(os.getenv("CAMPAIGN_NOTES_DIR", "./campaign_notes")) / "npcs"


def load_npc_memory(npc_name: str) -> dict:
    """Load persistent NPC state from file."""
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    memory_file = MEMORY_DIR / f"{npc_name.lower().replace(' ', '_')}.json"

    if memory_file.exists():
        return json.loads(memory_file.read_text())

    # Default NPC profile — expand this per character
    return {
        "name": npc_name,
        "personality": "Mysterious, guarded, deeply tied to Barovia's fate",
        "secrets": [],
        "relationship": "neutral",
        "interaction_count": 0,
        "history": [],
    }


def save_npc_memory(npc_name: str, memory: dict):
    """Persist NPC state back to file."""
    memory_file = MEMORY_DIR / f"{npc_name.lower().replace(' ', '_')}.json"
    memory_file.write_text(json.dumps(memory, indent=2))


def oracle_decides(client: anthropic.Anthropic, npc: dict, player_says: str) -> dict:
    """
    Oracle Agent (Opus): decides what the NPC will reveal and how they react.
    Returns a structured decision, not dialogue.
    """
    response = client.messages.create(
        model=ORACLE_MODEL,
        max_tokens=512,
        system=(
            "You are the DM's internal oracle for NPC behavior. "
            "Given an NPC's profile and what the player said, decide:\n"
            "1. What does the NPC reveal? (what information, if any)\n"
            "2. What is the NPC's emotional reaction?\n"
            "3. Does the relationship improve, worsen, or stay neutral?\n"
            "4. Any secrets the NPC almost reveals but holds back?\n\n"
            "Return JSON only: {reveal, emotion, relationship_delta, held_back}"
        ),
        messages=[{
            "role": "user",
            "content": (
                f"NPC: {json.dumps(npc, indent=2)}\n\n"
                f"Player says: \"{player_says}\"\n\n"
                f"This is interaction #{npc['interaction_count'] + 1} with this NPC."
            )
        }],
    )

    return json.loads(response.content[0].text)


def voice_speaks(client: anthropic.Anthropic, npc: dict, decision: dict,
                 player_says: str) -> str:
    """
    Voice Agent (Haiku): generates the actual dialogue based on the oracle's decision.
    Cheap — this is just text generation, not reasoning.
    """
    response = client.messages.create(
        model=VOICE_MODEL,
        max_tokens=512,
        system=(
            f"You are {npc['name']} in a gothic horror D&D campaign set in Barovia (Ravenloft). "
            f"Personality: {npc['personality']}. "
            "Stay in character. Speak as this character would — do not break the tone. "
            "Ravenloft is dark, hopeless, and beautiful. Characters are complex, not clichés."
        ),
        messages=[{
            "role": "user",
            "content": (
                f"The player says: \"{player_says}\"\n\n"
                f"Your internal state: emotion={decision['emotion']}\n"
                f"You may reveal: {decision['reveal']}\n"
                f"You are holding back: {decision['held_back']}\n\n"
                "Respond in character. 2-4 sentences."
            )
        }],
    )
    return response.content[0].text


def main():
    parser = argparse.ArgumentParser(description="Interact with a Ravenloft NPC via agent")
    parser.add_argument("--npc", required=True, help="NPC name (e.g., 'Madam Eva')")
    parser.add_argument("--player-says", required=True, help="What the player says to the NPC")
    args = parser.parse_args()

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    # Load persistent NPC memory
    npc = load_npc_memory(args.npc)

    print(f"\n[Oracle reasoning for {npc['name']}...]")
    decision = oracle_decides(client, npc, args.player_says)

    print(f"[Voice generating dialogue...]")
    dialogue = voice_speaks(client, npc, decision, args.player_says)

    # Update and persist NPC memory
    npc["interaction_count"] += 1
    npc["relationship"] = decision.get("relationship_delta", npc["relationship"])
    npc["history"].append({
        "player_said": args.player_says,
        "npc_replied": dialogue,
        "emotion": decision["emotion"],
    })
    save_npc_memory(args.npc, npc)

    # Output the dialogue (what the player sees)
    print(f"\n{npc['name']}: {dialogue}")
    print(f"\n[Relationship: {npc['relationship']} | Interactions: {npc['interaction_count']}]")


if __name__ == "__main__":
    main()
