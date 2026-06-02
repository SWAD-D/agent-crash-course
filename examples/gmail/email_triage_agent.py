"""
Email Triage Agent

Reads unread Gmail, classifies each email with Claude, applies labels.
This is a complete agentic loop: fetch → classify → act → repeat.

Run: python email_triage_agent.py
"""

import os
import json
import base64
from dotenv import load_dotenv
import anthropic
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.labels",
    "https://www.googleapis.com/auth/gmail.modify",
]

LABEL_NAMES = ["agent/urgent", "agent/waiting", "agent/archive", "agent/recruiter"]

MAX_EMAILS = 20  # safety cap — don't let the agent run forever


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


def get_or_create_label(service, name: str) -> str:
    labels = service.users().labels().list(userId="me").execute().get("labels", [])
    for label in labels:
        if label["name"] == name:
            return label["id"]

    new_label = service.users().labels().create(
        userId="me",
        body={"name": name, "labelListVisibility": "labelShow", "messageListVisibility": "show"},
    ).execute()
    return new_label["id"]


def fetch_unread_emails(service, max_results: int = MAX_EMAILS) -> list[dict]:
    result = service.users().messages().list(
        userId="me", q="is:unread", maxResults=max_results
    ).execute()

    messages = result.get("messages", [])
    emails = []

    for msg in messages:
        full = service.users().messages().get(userId="me", id=msg["id"], format="full").execute()
        headers = {h["name"]: h["value"] for h in full["payload"]["headers"]}
        snippet = full.get("snippet", "")
        emails.append({
            "id": msg["id"],
            "from": headers.get("From", ""),
            "subject": headers.get("Subject", ""),
            "snippet": snippet[:500],  # keep context window tight
        })

    return emails


def classify_emails_with_claude(emails: list[dict]) -> list[dict]:
    """Single Claude call to classify all emails at once — efficient, not one call per email."""
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    email_text = json.dumps(emails, indent=2)

    # Use Haiku for classification — cheap, fast, good enough
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=(
            "You are an email triage assistant. Classify each email into exactly one category:\n"
            "- urgent: needs a response today\n"
            "- waiting: I sent something and am waiting for a reply\n"
            "- recruiter: job/recruiting outreach\n"
            "- archive: newsletters, notifications, no action needed\n\n"
            "Return ONLY a JSON array: [{\"id\": \"...\", \"label\": \"...\", \"reason\": \"...\"}]"
        ),
        messages=[{"role": "user", "content": f"Classify these emails:\n{email_text}"}],
    )

    return json.loads(response.content[0].text)


def apply_labels(service, classifications: list[dict], label_ids: dict):
    for item in classifications:
        label_name = f"agent/{item['label']}"
        label_id = label_ids.get(label_name)
        if not label_id:
            continue

        service.users().messages().modify(
            userId="me",
            id=item["id"],
            body={"addLabelIds": [label_id]},
        ).execute()
        print(f"  ✓ {item['id'][:8]}... → {label_name} ({item['reason']})")


def main():
    print("Email Triage Agent starting...")

    service = get_gmail_service()

    # Ensure our labels exist
    label_ids = {name: get_or_create_label(service, name) for name in LABEL_NAMES}
    print(f"Labels ready: {list(label_ids.keys())}")

    # Fetch unread emails
    emails = fetch_unread_emails(service)
    if not emails:
        print("No unread emails. Done.")
        return

    print(f"Fetched {len(emails)} unread emails. Classifying...")

    # Classify with Claude (single call for the whole batch)
    classifications = classify_emails_with_claude(emails)

    # Apply labels
    print("Applying labels:")
    apply_labels(service, classifications, label_ids)

    print(f"\nDone. Processed {len(classifications)} emails.")


if __name__ == "__main__":
    main()
