# GTM Career OS Agent Examples

Agents that feed the GTM Career OS app — research, outreach, pipeline management.

## Setup

```bash
pip install anthropic python-dotenv
```

Required env vars:
```
ANTHROPIC_API_KEY=...
```

## Agent

### `job_research_agent.py`

Fan-out pattern:
1. Takes a list of target companies
2. Spawns parallel Claude calls to research each one
3. Aggregates into a ranked report

Demonstrates: fan-out, parallel execution, aggregation.

Input: `targets.json` — list of company names or LinkedIn URLs
Output: `research_report.md` — ranked by fit, with outreach hooks
