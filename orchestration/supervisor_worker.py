"""
Pattern: Supervisor / Worker

Supervisor plans the work → Workers execute → Supervisor reviews.

Demo task: Supervisor breaks down "prepare for a D&D session" into tasks,
workers execute each, supervisor assembles the result.

This pattern shines when:
- You don't know the steps in advance
- Tasks can fail and need replanning
- You need quality control at the end
"""

import os
import json
from dotenv import load_dotenv
import anthropic

load_dotenv()

GOAL = "Prepare for tonight's D&D Ravenloft session. Last session ended with the party escaping Castle Ravenloft and finding refuge in the village of Krezk."


def supervisor_plan(client: anthropic.Anthropic, goal: str) -> list[dict]:
    """Supervisor: break the goal into concrete sub-tasks for workers."""
    response = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=512,
        system=(
            "You are a D&D DM assistant and project manager. "
            "Break down session prep goals into discrete tasks that can be executed independently. "
            "Return JSON: [{\"task_id\": str, \"description\": str, \"worker_instructions\": str}]"
        ),
        messages=[{"role": "user", "content": f"Goal: {goal}"}],
    )
    return json.loads(response.content[0].text)


def worker_execute(client: anthropic.Anthropic, task: dict) -> dict:
    """Worker: execute one task. Uses Haiku for speed/cost."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        system=(
            "You are a D&D session prep assistant. Execute the given task precisely. "
            "Be specific and usable at the table. Format for quick DM reference."
        ),
        messages=[{
            "role": "user",
            "content": f"Task: {task['description']}\n\nInstructions: {task['worker_instructions']}"
        }],
    )
    return {
        "task_id": task["task_id"],
        "description": task["description"],
        "output": response.content[0].text,
        "status": "done",
    }


def supervisor_review(client: anthropic.Anthropic, goal: str, results: list[dict]) -> str:
    """Supervisor: assemble worker outputs into a coherent session prep document."""
    response = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=1024,
        system=(
            "You are a D&D DM assistant. Assemble these task outputs into a "
            "clean, organized session prep document the DM can use at the table. "
            "Format: markdown. Sections: Overview, NPCs, Encounters, Locations, Notes."
        ),
        messages=[{
            "role": "user",
            "content": (
                f"Original goal: {goal}\n\n"
                f"Worker outputs:\n{json.dumps(results, indent=2)}\n\n"
                "Assemble into the session prep doc."
            )
        }],
    )
    return response.content[0].text


def main():
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    print(f"Goal: {GOAL}\n")

    print("[Supervisor] Planning tasks...")
    tasks = supervisor_plan(client, GOAL)
    print(f"[Supervisor] Created {len(tasks)} tasks: {[t['task_id'] for t in tasks]}")

    results = []
    for task in tasks:
        print(f"[Worker] Executing: {task['description'][:60]}...")
        result = worker_execute(client, task)
        results.append(result)
        print(f"[Worker] Done: {task['task_id']}")

    print("[Supervisor] Reviewing and assembling...")
    final_doc = supervisor_review(client, GOAL, results)

    print("\n" + "="*60)
    print("SESSION PREP DOCUMENT")
    print("="*60)
    print(final_doc)

    with open("session_prep.md", "w") as f:
        f.write(f"# Session Prep\n*Goal: {GOAL}*\n\n{final_doc}")
    print("\nSaved to session_prep.md")


if __name__ == "__main__":
    main()
