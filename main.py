import os.path
from datetime import datetime, timedelta

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def get_gmail_service():
  """Shows basic usage of the Gmail API.
  Lists the user's Gmail labels.
  """
  creds = None
  # The file token.json stores the user's access and refresh tokens, and is
  # created automatically when the authorization flow completes for the first
  # time.
  if os.path.exists("secret/token.json"):
    creds = Credentials.from_authorized_user_file("secret/token.json", SCOPES)
  # If there are no (valid) credentials available, let the user log in.
  if not creds or not creds.valid:
    if creds and creds.expired and creds.refresh_token:
      creds.refresh(Request())
    else:
      flow = InstalledAppFlow.from_client_secrets_file(
          "secret/credentials.json", SCOPES
      )
      creds = flow.run_local_server(port=0)
    # Save the credentials for the next run
    with open("secret/token.json", "w") as token:
      token.write(creds.to_json())

  service = build("gmail", "v1", credentials=creds)
  return service

def build_today_query():
  """Build gmail search query for today's date + phrases."""
  # Use local time (e.g Asia/Jakarta)
  today = datetime.now().date()
  tomorrow = today + timedelta(days=1)

  today_str = today.strftime("%Y/%m/%d")
  tomorrow_str = tomorrow.strftime("%Y/%m/%d")

  # Gmail searh query:
  #   - phrase match, searching using text
  #   - date filter, `after:` means today and `before:` means tomorrow (so it's only today)
  query = (
    f"\"Kamu telah melakukan transfer\" OR \"Kamu telah membayar\" "
    f"after:{today_str} before:{tomorrow_str}"
  )

  return query

def get_message_header(headers, name):
  """Helper to get a header value by name from Gmail message headers."""
  for h in headers:
    if h.get("name", "").lower() == name.lower():
      return h.get("value", "")

  return ""

def main():
  service = get_gmail_service()
  query = build_today_query()
  print("Using query:", query)

  message_result = service.users().messages().list(
    userId="me",
    q=query
  ).execute()

  messages = message_result.get("messages", [])

  if not messages:
    print("No matching emails found for today.")
    return

  print(f"Found {len(messages)} message(s):\n")

  for m in messages:
    msg = service.users().messages().get(
      userId="me",
      id=m["id"],
      format="metadata",
      metadataHeaders=["Subject", "Date", "From"]
    ).execute()

    headers = msg.get("payload", {}).get("headers", [])
    subject = get_message_header(headers, "Subject")
    date = get_message_header(headers, "Date")
    from_ = get_message_header(headers, "From")
    snippet = msg.get("snippet", "")

    print("======================================")
    print(f"From   : {from_}")
    print(f"Date   : {date}")
    print(f"Subject: {subject}")
    print(f"Snippet: {snippet}")
    print("======================================\n")

if __name__ == "__main__":
  main()
