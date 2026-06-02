# GitHub as an Agent Platform

GitHub isn't just a code host. For agents, it provides:

| GitHub Feature | Agent Use |
|---|---|
| **Actions** | Schedule + trigger agent runs |
| **Issues** | Task queue: open issue = new agent task |
| **Webhooks** | React to events (push, PR, issue created) |
| **Repo files** | Shared state, agent memory, config |
| **Secrets** | Secure storage for API keys |
| **Artifacts** | Store agent outputs (reports, exports) |
| **Releases** | Version your agent's prompts like code |

## The Core Trigger Types

### 1. Scheduled (Cron)
Run an agent on a schedule:

```yaml
on:
  schedule:
    - cron: '0 8 * * 1'  # Every Monday at 8am
```

Good for: daily digest, weekly reviews, batch processing.

**Cost warning:** Every scheduled run = API calls. Start with weekly, not daily.

### 2. Event-Triggered
Run when something happens:

```yaml
on:
  issues:
    types: [opened]        # new issue = new agent task
  push:
    branches: [main]       # code push → run review agent
  pull_request:
    types: [opened, synchronize]
```

Good for: PR review agents, issue triage, deployment validators.

### 3. Manual (workflow_dispatch)
Run on demand via the GitHub UI or API:

```yaml
on:
  workflow_dispatch:
    inputs:
      task:
        description: 'What should the agent do?'
        required: true
```

Good for: one-off research tasks, "run this now" workflows.

## How Agent Code Runs in Actions

```yaml
jobs:
  run-agent:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install deps
        run: pip install anthropic python-dotenv

      - name: Run agent
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          GMAIL_TOKEN: ${{ secrets.GMAIL_TOKEN }}
        run: python agents/email_digest.py

      - name: Upload output
        uses: actions/upload-artifact@v4
        with:
          name: agent-output
          path: output/
```

## Storing Secrets Safely

**Never put API keys in code or repo files.**

Store secrets in GitHub → Settings → Secrets and Variables → Actions:
- `ANTHROPIC_API_KEY`
- `GMAIL_TOKEN`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_KEY`

Access them in Actions as `${{ secrets.SECRET_NAME }}`.

Locally, use a `.env` file (in `.gitignore`):

```bash
# .env (never committed)
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_TOKEN=...
```

```python
# In your agent
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("ANTHROPIC_API_KEY")
```

## Using the Repo as Agent State

Agents can read and write files in the repo during a run. This gives them persistent memory across runs.

```yaml
- name: Run agent with repo memory
  run: python agents/weekly_review.py

- name: Commit agent output back to repo
  run: |
    git config user.name "agent-bot"
    git config user.email "agent@noreply.github.com"
    git add state/
    git diff --staged --quiet || git commit -m "agent: weekly review $(date +%Y-%m-%d)"
    git push
```

Now the next run can read `state/` to know what happened last time.

## Using Issues as a Task Queue

```python
# agent reads open issues tagged "agent-task"
issues = github.get_issues(labels=["agent-task"])

for issue in issues:
    result = run_agent(issue.body)
    github.create_comment(issue.number, result)
    github.close_issue(issue.number)
```

```yaml
# Triggered whenever a new issue is opened with the label
on:
  issues:
    types: [labeled]
```

This is a clean pattern: humans create issues describing what they want, agents do the work, results appear as comments.

## Architecture: Event → Agent → Output

```
GitHub Event (schedule / issue / push)
    │
    ▼
GitHub Actions Runner
    │  sets env vars from Secrets
    │  checks out repo (agent's "file system")
    ▼
Python Agent Script
    │  loops: observe → Claude → act → ...
    │  reads/writes state/ in repo
    ▼
Output
    ├── Committed back to repo (state files, reports)
    ├── Posted as issue comment
    ├── Uploaded as artifact
    └── Sent via email / webhook
```

## The Simplest Possible Agent Action

```yaml
# .github/workflows/hello-agent.yml
name: Hello Agent (manual only)
on:
  workflow_dispatch:

jobs:
  agent:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install anthropic
      - name: Ask Claude something
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          python -c "
          import anthropic, os
          client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
          msg = client.messages.create(
              model='claude-haiku-4-5-20251001',
              max_tokens=256,
              messages=[{'role': 'user', 'content': 'Say hello and list 3 agent use cases.'}]
          )
          print(msg.content[0].text)
          "
```

This is the atomic unit. Everything else is elaboration.
