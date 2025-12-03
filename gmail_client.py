"""Gmail API client for fetching expense emails."""
import os.path
import base64
from datetime import datetime, timedelta

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from bs4 import BeautifulSoup

from config import GMAIL_SCOPES, GMAIL_CREDENTIALS_PATH, GMAIL_TOKEN_PATH


def get_gmail_service():
    """Authenticate and return Gmail API service."""
    creds = None

    if os.path.exists(GMAIL_TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(GMAIL_TOKEN_PATH, GMAIL_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                GMAIL_CREDENTIALS_PATH, GMAIL_SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(GMAIL_TOKEN_PATH, "w") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    return service


def build_today_query():
    """Build Gmail search query for today's date + payment phrases."""
    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)

    today_str = today.strftime("%Y/%m/%d")
    tomorrow_str = tomorrow.strftime("%Y/%m/%d")

    query = (
        f'"Kamu telah melakukan transfer" OR "Kamu telah membayar" '
        f'after:{today_str} before:{tomorrow_str}'
    )

    return query


def get_message_header(headers, name):
    """Helper to get a header value by name from Gmail message headers."""
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def get_message_metadata(service, message_id):
    """Fetch message metadata (headers and snippet)."""
    msg = service.users().messages().get(
        userId="me",
        id=message_id,
        format="metadata",
        metadataHeaders=["Subject", "Date", "From"]
    ).execute()

    headers = msg.get("payload", {}).get("headers", [])

    return {
        "message_id": message_id,
        "from": get_message_header(headers, "From"),
        "date": get_message_header(headers, "Date"),
        "subject": get_message_header(headers, "Subject"),
        "snippet": msg.get("snippet", "")
    }


def get_message_body(service, message_id):
    """Retrieve message body and extract content from HTML with class 'body'."""
    msg = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    payload = msg.get("payload", {})
    body_text = ""

    # Handle different message structures
    if "parts" in payload:
        # Multipart message - look for HTML part
        for part in payload["parts"]:
            if part.get("mimeType") == "text/html":
                data = part.get("body", {}).get("data", "")
                if data:
                    html_content = base64.urlsafe_b64decode(data).decode('utf-8')

                    # Parse HTML and extract element with class 'body'
                    soup = BeautifulSoup(html_content, 'html.parser')
                    body_element = soup.find(class_='body')

                    if body_element:
                        body_text = body_element.get_text(strip=True)
                    else:
                        # Fallback: use entire text if .body class not found
                        body_text = soup.get_text(strip=True)
                    break
            elif part.get("mimeType") == "text/plain":
                # Fallback to plain text if no HTML
                data = part.get("body", {}).get("data", "")
                if data:
                    body_text = base64.urlsafe_b64decode(data).decode('utf-8')
    else:
        # Single part message
        data = payload.get("body", {}).get("data", "")
        if data:
            decoded = base64.urlsafe_b64decode(data).decode('utf-8')

            # Try to parse as HTML
            soup = BeautifulSoup(decoded, 'html.parser')
            body_element = soup.find(class_='body')

            if body_element:
                body_text = body_element.get_text(strip=True)
            else:
                body_text = soup.get_text(strip=True)

    return body_text


def fetch_todays_messages(service):
    """Fetch all messages matching today's payment query."""
    query = build_today_query()
    print(f"Using query: {query}")

    result = service.users().messages().list(
        userId="me",
        q=query
    ).execute()

    messages = result.get("messages", [])
    return messages
