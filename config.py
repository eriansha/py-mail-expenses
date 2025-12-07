"""Configuration and credential management."""
import os
import os.path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Gmail API scopes
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# Credential paths
GMAIL_CREDENTIALS_PATH = "secret/credentials.json"
GMAIL_TOKEN_PATH = "secret/token.json"
ANTHROPIC_API_KEY_PATH = "secret/anthropic_api_key.txt"

# Google Sheets API scopes
SHEETS_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# Sheets credential paths
SHEETS_CREDENTIALS_PATH = "secret/credentials.json"
SHEETS_TOKEN_PATH = "secret/sheets_token.json"

def get_anthropic_api_key():
    """Load Anthropic API key from secret directory or environment."""
    if os.path.exists(ANTHROPIC_API_KEY_PATH):
        with open(ANTHROPIC_API_KEY_PATH, 'r') as f:
            return f.read().strip()

    # Fallback to environment variable
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        raise ValueError(
            f"Anthropic API key not found. "
            f"Create {ANTHROPIC_API_KEY_PATH} or set ANTHROPIC_API_KEY env var"
        )
    return api_key


def get_spreadsheet_config():
    """Load spreadsheet configuration from environment variables."""
    spreadsheet_id = os.environ.get('SPREADSHEET_ID')
    sheet_name = os.environ.get('SHEET_NAME', 'Transactions')  # Default to 'Transactions'

    if not spreadsheet_id:
        raise ValueError(
            "SPREADSHEET_ID environment variable not set. "
            "Please set it to your Google Sheets spreadsheet ID."
        )

    return {
        'spreadsheet_id': spreadsheet_id,
        'sheet_name': sheet_name
    }


def get_column_config():
    """Load column configuration from environment variables.

    Returns:
        dict with keys 'date', 'amount', 'remark' containing column letters
    """
    return {
        'date': os.environ.get('COLUMN_DATE', 'B'),      # Default to column B
        'amount': os.environ.get('COLUMN_AMOUNT', 'C'),  # Default to column C
        'remark': os.environ.get('COLUMN_REMARK', 'D')   # Default to column D
    }
