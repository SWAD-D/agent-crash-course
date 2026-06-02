"""
Job Research Agent — GTM Career OS

Fan-out pattern: research N companies in parallel, aggregate into a ranked report.

Demonstrates:
  - asyncio fan-out for parallel Claude calls
  - Structured output (JSON) from each worker
  - Aggregation by a supervisor agent
  - Cost control: Haiku for research workers, Opus only for final ranking

Run: python job_research_agent.py --companies "Stripe,Rippling,Brex" --role "Head of GTM"
"""

import os
import json
import asyncio
import argparse
from datetime import datetime
from dotenv import load_dotenv
import anthropic

load_dotenv()

WORKER_MODEL = "claude-haiku-4-5-20251001"   # parallel research workers
SUPERVISOR_MODEL = "claude-opus-4-8"         # final ranking and synthesis


async def research_company(client: anthropic.Anthropic, company: str, role: str) -> dict:
    """
    Worker agent: research one company.
    Returns structured JSON so the supervisor can aggregate reliably.
    Note: Anthropic client is sync; we use asyncio.to_thread for concurrency.
    """
    def _call():
        return client.messages.create(
            model=WORKER_MODEL,
            max_tokens=768,
            system=(
                "You are a career research assistant. Research the given company for a GTM/sales leader. "
                "Return ONLY valid JSON with these fields:\n"
                "{\n"
                "  \"company\": str,\n"
                "  \"stage\": str,          // Series A, B, public, etc.\n"
                "  \"headcount\": str,      // approximate\n"
                "  \"gtm_motion\": str,     // PLG, enterprise, SMB, etc.\n"
                "  \"recent_news\": str,    // 1-2 relevant recent items\n"
                "  \"why_fit\": str,        // why a GTM leader would thrive here\n"
                "  \"red_flags\": str,      // honest concerns\n"
                "  \"outreach_hook\": str   // personalized opening line for cold outreach\n"
                "}\n"
                "Use your training knowledge. If uncertain, say so briefly."
            ),
            messages=[{
                "role": "user",
                "content": f"Research {company} for a candidate targeting a {role} role."
            }],
        )

    response = await asyncio.to_thread(_call)
    text = response.content[0].text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # graceful fallback if Claude adds markdown fencing
        import re
        match = re.search(r'\{.*\}', text, re.DOTALL)
        return json.loads(match.group()) if match else {"company": company, "error": text}


async def research_all(companies: list[str], role: str) -> list[dict]:
    """Fan-out: research all companies in parallel."""
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    tasks = [research_company(client, company, role) for company in companies]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    output = []
    for company, result in zip(companies, results):
        if isinstance(result, Exception):
            output.append({"company": company, "error": str(result)})
        else:
            output.append(result)
    return output


def rank_and_synthesize(research_results: list[dict], role: str) -> str:
    """Supervisor: aggregate research into a ranked report."""
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    response = client.messages.create(
        model=SUPERVISOR_MODEL,
        max_tokens=2048,
        system=(
            "You are a senior career strategist. Given research on multiple companies, "
            "create a ranked target list for a GTM leader job search. "
            "Format as markdown. Rank 1 = strongest fit. "
            "For each company: rank, verdict (1 line), top 2 reasons, one concern, outreach hook. "
            "End with a 3-sentence strategy summary."
        ),
        messages=[{
            "role": "user",
            "content": (
                f"Role being targeted: {role}\n\n"
                f"Company research:\n{json.dumps(research_results, indent=2)}\n\n"
                "Rank these targets and create the report."
            )
        }],
    )
    return response.content[0].text


def main():
    parser = argparse.ArgumentParser(description="Research job targets with parallel agents")
    parser.add_argument("--companies", required=True,
                        help="Comma-separated company names")
    parser.add_argument("--role", default="Head of GTM",
                        help="Target role title")
    parser.add_argument("--output", default="research_report.md",
                        help="Output file path")
    args = parser.parse_args()

    companies = [c.strip() for c in args.companies.split(",")]
    print(f"Researching {len(companies)} companies in parallel: {companies}")

    # Fan-out research
    research_results = asyncio.run(research_all(companies, args.role))
    print(f"Research complete. Synthesizing with supervisor agent...")

    # Supervisor synthesis
    report = rank_and_synthesize(research_results, args.role)

    # Save
    header = f"# GTM Target Research Report\n*{args.role} | {datetime.now().strftime('%B %-d, %Y')}*\n\n"
    output = header + report
    with open(args.output, "w") as f:
        f.write(output)

    print(f"\nReport saved to {args.output}")
    print(report)


if __name__ == "__main__":
    main()
