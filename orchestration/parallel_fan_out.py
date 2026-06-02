"""
Pattern: Fan-Out / Fan-In

One input → N parallel workers → one aggregator.

Demo task: research 5 topics simultaneously, then synthesize.

Key insight: asyncio.gather() lets you fire N Claude calls at the same time.
Without parallelism, 5 calls × 3s each = 15s. With parallelism: ~3s.
"""

import os
import asyncio
from dotenv import load_dotenv
import anthropic

load_dotenv()

TOPICS = [
    "Claude AI agent tool use capabilities",
    "GitHub Actions cost optimization",
    "Python asyncio best practices",
    "Supabase real-time subscriptions",
    "GTM strategy for PLG companies",
]


async def research_topic(semaphore: asyncio.Semaphore, client: anthropic.Anthropic,
                         topic: str) -> dict:
    """Worker: one Claude call per topic."""
    async with semaphore:
        def _call():
            return client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=256,
                messages=[{
                    "role": "user",
                    "content": f"In 3 bullet points, what are the most important things to know about: {topic}"
                }],
            )

        response = await asyncio.to_thread(_call)
        return {"topic": topic, "summary": response.content[0].text}


def synthesize(client: anthropic.Anthropic, results: list[dict]) -> str:
    """Aggregator: single Opus call to synthesize all worker output."""
    import json
    response = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=512,
        messages=[{
            "role": "user",
            "content": (
                "Here are research summaries on several topics. "
                "Synthesize them into a cohesive 1-paragraph executive summary that "
                "connects the themes across topics.\n\n"
                + json.dumps(results, indent=2)
            )
        }],
    )
    return response.content[0].text


async def main_async():
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    semaphore = asyncio.Semaphore(5)  # max 5 concurrent calls

    print(f"Fanning out to {len(TOPICS)} worker agents in parallel...")
    tasks = [research_topic(semaphore, client, t) for t in TOPICS]
    results = await asyncio.gather(*tasks)

    print("All workers done. Synthesizing...")
    synthesis = synthesize(client, list(results))

    print("\n=== Worker Outputs ===")
    for r in results:
        print(f"\n**{r['topic']}**")
        print(r["summary"])

    print("\n=== Synthesis ===")
    print(synthesis)


def main():
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
