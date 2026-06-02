"""
Daily Email Digest Agent

Reads the last 24 hours of email and produces a structured digest.
Demonstrates: fetch → summarize → structured output pattern.

Run: python daily_digest_agent.py
Or pipe to a file: python daily_digest_agent.py > digest.md
"""

import os
import json
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
import anthropic
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def get_gmail_service():
    creds = None
    token_path = os.getenv("GMAIL_TOKEN_PATH", "token.json")
    creds_path = os.getenv("GMAIL_CREDENTIALS_PATH", "credentials.json")

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def fetch_last_24h(service) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y/%m/%d")
    result = service.users().messages().list(
        userId="me", q=f"after:{since}", maxResults=50
    ).execute()

    emails = []
    for msg in result.get("messages", []):
        full = service.users().messages().get(userId="me", id=msg["id"], format="metadata",
                                              metadataHeaders=["From", "Subject", "Date"]).execute()
        headers = {h["name"]: h["value"] for h in full["payload"]["headers"]}
        emails.append({
            "from": headers.get("From", ""),
            "subject": headers.get("Subject", "(no subject)"),
            "date": headers.get("Date", ""),
            "snippet": full.get("snippet", "")[:300],
        })

    return emails


def generate_digest(emails: list[dict]) -> str:
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    email_data = json.dumps(emails, indent=2)
    today = datetime.now().strftime("%A, %B %-d, %Y")

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=2048,
        system=(
            "You are a personal assistant creating a morning email digest. "
            "Be concise but complete. Use markdown formatting. "
            "Group by theme. Flag anything that looks time-sensitive."
        ),
        messages=[{
            "role": "user",
            "content": (
                f"Create a digest for {today} from these emails received in the last 24 hours.\n\n"
                f"Format:\n"
                f"# Email Digest — {today}\n\n"
                f"## Action Required\n(emails needing a response)\n\n"
                f"## FYI / Updates\n(informational, no action needed)\n\n"
                f"## Recruiters & Opportunities\n(job/recruiting outreach)\n\n"
                f"## Noise\n(newsletters, notifications — just list subjects)\n\n"
                f"Emails:\n{email_data}"
            )
        }],
    )

    return response.content[0].text


def main():
    service = get_gmail_service()
    print("Fetching last 24 hours of email...", flush=True)

    emails = fetch_last_24h(service)

    if not emails:
        print("# Email Digest\n\nNo emails in the last 24 hours.")
        return

    print(f"Found {len(emails)} emails. Generating digest...\n", flush=True)
    digest = generate_digest(emails)
    print(digest)


if __name__ == "__main__":
    main()
