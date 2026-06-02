# Gmail Agent Examples

These agents connect to Gmail via OAuth and use Claude to triage, summarize, and respond to emails.

## Setup

```bash
pip install anthropic google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client python-dotenv
```

Required env vars:
```
ANTHROPIC_API_KEY=...
GMAIL_CREDENTIALS_PATH=./credentials.json   # OAuth client secret from Google Cloud
GMAIL_TOKEN_PATH=./token.json               # Auto-created on first auth
```

To get Gmail credentials:
1. Go to Google Cloud Console → APIs & Services → Credentials
2. Create OAuth 2.0 Client ID (Desktop app)
3. Download as `credentials.json`
4. Run either script once — it'll open a browser for OAuth

## Agents

### `email_triage_agent.py`
Reads unread emails, classifies each one, and applies Gmail labels automatically.

Labels it creates/applies:
- `agent/urgent` — needs response today
- `agent/waiting` — waiting on someone else
- `agent/archive` — no action needed
- `agent/recruiter` — recruiter outreach

### `daily_digest_agent.py`
Summarizes the last 24 hours of email into a single structured digest. 
Outputs to console or optionally emails it to yourself.

Good as a scheduled morning run (see `../../github_actions/templates/`).
