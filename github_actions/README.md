# GitHub Actions — Agent Templates

These are **templates only**. They are all disabled by default (`if: false` guard or no trigger).

**Do not enable scheduled workflows without first reviewing what they'll cost.**
Even a daily run that takes 30s can accumulate credits quickly at scale.

## Templates

| File | What It Shows |
|---|---|
| `templates/scheduled_agent.yml` | How to run an agent on a schedule (weekly digest) |
| `templates/pr_review_agent.yml` | How to trigger an agent on a GitHub event (PR opened) |

## How to Enable a Template

1. Copy the template to `.github/workflows/`
2. Remove the `if: false` guard on the job
3. Add the required secrets in GitHub → Settings → Secrets and Variables → Actions:
   - `ANTHROPIC_KEY`
   - `GMAIL_TOKEN` (if using Gmail)
4. Test with `workflow_dispatch` first before enabling the schedule

## Required GitHub Secrets

Before enabling any workflow:
```
ANTHROPIC_KEY          → your Anthropic API key (sk-ant-...)
GMAIL_CREDENTIALS      → contents of credentials.json (base64 encoded)
GMAIL_TOKEN            → contents of token.json (base64 encoded)
```

To base64 encode a file for a secret:
```bash
base64 -i credentials.json | pbcopy   # copies to clipboard on Mac
```

## Cost Estimates (approximate)

| Workflow | Frequency | Estimated Cost |
|---|---|---|
| Email digest (Haiku) | Daily | ~$0.01/day = $3/month |
| Email triage (Haiku, 50 emails) | Daily | ~$0.05/day = $1.50/month |
| Weekly review (Opus) | Weekly | ~$0.10/week = $0.40/month |
| PR review (Opus) | Per PR | ~$0.05-0.20/PR |

Always set `max_tokens` and use Haiku where Opus isn't needed.
