"""Google Sheets API client for logging transactions."""
import os.path
from datetime import datetime
from email.utils import parsedate_to_datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import (
    SHEETS_SCOPES,
    SHEETS_CREDENTIALS_PATH,
    SHEETS_TOKEN_PATH,
    get_spreadsheet_config,
    get_column_config
)


def get_sheets_service():
    """Authenticate and return Google Sheets API service."""
    creds = None

    if os.path.exists(SHEETS_TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(SHEETS_TOKEN_PATH, SHEETS_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"Token refresh failed ({e}), initiating new OAuth flow...")
                creds = None  # Force new OAuth flow

        if not creds:
            if not os.path.exists(SHEETS_CREDENTIALS_PATH):
                raise FileNotFoundError(
                    f"Sheets credentials not found at {SHEETS_CREDENTIALS_PATH}. "
                    f"Please download OAuth2 credentials from Google Cloud Console."
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                SHEETS_CREDENTIALS_PATH, SHEETS_SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(SHEETS_TOKEN_PATH, "w") as token:
            token.write(creds.to_json())

    service = build("sheets", "v4", credentials=creds)
    return service


def parse_email_date(email_date_str):
    """Parse email Date header and format as dd/mm/yyyy.

    Args:
        email_date_str: Date string from email header (e.g., "Tue, 3 Dec 2024 10:30:00 +0700")

    Returns:
        Formatted date string as dd/mm/yyyy (e.g., "03/12/2024")
    """
    try:
        # Parse email date using email.utils
        dt = parsedate_to_datetime(email_date_str)
        # Format as dd/mm/yyyy
        return dt.strftime("%d/%m/%Y")
    except Exception as e:
        print(f"Warning: Failed to parse date '{email_date_str}': {e}")
        # Fallback to current date
        return datetime.now().strftime("%d/%m/%Y")


def find_last_row(service, spreadsheet_id, sheet_name, column):
    """Find the last row with data in a specific column.

    Args:
        service: Google Sheets service instance
        spreadsheet_id: Target spreadsheet ID
        sheet_name: Sheet name (tab name)
        column: Column letter (e.g., 'B')

    Returns:
        Last row number with data (0 if empty)
    """
    try:
        # Read entire column to find last row
        range_name = f"{sheet_name}!{column}:{column}"
        result = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=range_name
        ).execute()

        values = result.get('values', [])
        return len(values)
    except HttpError as e:
        print(f"Warning: Failed to read sheet, assuming empty: {e}")
        return 0


def write_transactions(service, transactions):
    """Write transactions to Google Sheets.

    Args:
        service: Google Sheets service instance
        transactions: List of transaction dicts with 'date', 'amount', 'remark'

    Returns:
        True if successful, False otherwise
    """
    if not transactions:
        print("No transactions to write.")
        return True

    try:
        config = get_spreadsheet_config()
        columns = get_column_config()
        spreadsheet_id = config['spreadsheet_id']
        sheet_name = config['sheet_name']

        # Find last row in date column
        last_row = find_last_row(service, spreadsheet_id, sheet_name, columns['date'])
        start_row = last_row + 1

        # Format data as 2D array for batch write
        values = []
        for txn in transactions:
            row = [
                txn.get('date', 'N/A'),        # Date column
                txn.get('amount', ''),         # Amount column (numeric)
                txn.get('remark', 'N/A')       # Remark column
            ]
            values.append(row)

        # Define range for writing
        end_row = start_row + len(values) - 1
        range_name = f"{sheet_name}!{columns['date']}{start_row}:{columns['remark']}{end_row}"

        # Write to sheets
        body = {
            'values': values
        }

        result = service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption='USER_ENTERED',  # Let Sheets parse dates and numbers
            body=body
        ).execute()

        updated_cells = result.get('updatedCells', 0)
        print(f"\nSuccessfully wrote {len(transactions)} transaction(s) to Google Sheets")
        print(f"Range: {range_name}")
        print(f"Updated {updated_cells} cells")

        return True

    except HttpError as e:
        print(f"\nError writing to Google Sheets: {e}")
        return False
    except Exception as e:
        print(f"\nUnexpected error writing to Google Sheets: {e}")
        return False


def save_transactions_backup(transactions):
    """Save transactions to local JSON file as backup with timestamp.

    Args:
        transactions: List of transaction dicts

    Returns:
        Filename of the saved backup
    """
    import json

    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"backup/{timestamp}_transactions_backup.json"

    try:
        with open(filename, 'w') as f:
            json.dump(transactions, indent=2, fp=f)
        print(f"Backup saved to {filename}")
        return filename
    except Exception as e:
        print(f"Failed to save backup: {e}")
        return None
