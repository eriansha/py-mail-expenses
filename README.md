# Personal Expense Tracker from Email

Automated expense tracking system that monitors Gmail for bank transaction notifications and extracts transaction details for personal finance management.

## Overview

This tool automatically tracks your daily expenses by:
- Monitoring your Gmail inbox for payment notification emails
- Extracting transaction amounts and descriptions using AI
- Logging expenses to Google Sheets for easy tracking and analysis

**Current Status**: v0.1 - Basic Gmail fetcher that retrieves and displays transaction email metadata.

## Features

### Currently Available
- Gmail API integration with OAuth2 authentication
- Daily search for Indonesian banking transaction emails
- Displays transaction email metadata (sender, date, subject, snippet)
- Searches for phrases: "Kamu telah melakukan transfer" and "Kamu telah membayar"

### Planned Features
- AI-powered extraction of transaction amounts and descriptions from email body
- Automatic logging to Google Sheets
- Support for multiple languages and banking providers
- Transaction categorization
- Historical data export

## Prerequisites

- Python 3.7+
- Gmail account
- Google Cloud Project with Gmail API enabled
- OAuth2 credentials from Google Cloud Console

## Setup

### 1. Install Dependencies

```bash
pip install google-auth-oauthlib google-auth google-api-python-client
```

### 2. Configure Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop application)
5. Download credentials JSON file
6. Place it as `secret/credentials.json`

### 3. Create Secret Directory

```bash
mkdir -p secret
# Place your credentials.json in the secret/ directory
```

## Usage

Run the script to fetch today's transaction emails:

```bash
python main.py
```

On first run, it will:
1. Open your browser for Gmail authentication
2. Generate `secret/token.json` for subsequent runs
3. Display any matching transaction emails from today

### Re-authenticating

If you modify the Gmail API scopes or need to re-authenticate:

```bash
rm secret/token.json
python main.py
```

## How It Works

The system follows this workflow (see `docs/design/user-diagram.jpeg` for visual):

1. **User makes payment** → Bank system processes transaction
2. **Bank sends notification** → Transaction email arrives in Gmail
3. **Script searches Gmail** → Queries emails with specific phrases and today's date
4. **Emails retrieved** → Displays transaction notification metadata
5. **(Planned) AI extraction** → Claude API extracts amount and description from email body
6. **(Planned) Data storage** → Transaction logged to Google Sheets

### Architecture

**Single-file application** (`main.py`) with modular functions:

- `get_gmail_service()` - Handles OAuth2 authentication and token management
- `build_today_query()` - Constructs date-filtered Gmail search queries
- `get_message_header()` - Helper to extract specific email headers
- `main()` - Orchestrates email search and display

### Locale Settings

Currently configured for:
- Indonesian banking emails
- Asia/Jakarta timezone
- Search phrases: "Kamu telah melakukan transfer" OR "Kamu telah membayar"

To modify for other regions, edit the query in `build_today_query()` function.

## Configuration

### Modifying Search Phrases

Edit `main.py` line 52 to customize search terms:

```python
query = (
  f'"Your custom phrase" OR "Another phrase" '
  f'after:{today_str} before:{tomorrow_str}'
)
```

### Changing API Scopes

If you need different Gmail permissions, modify `SCOPES` at `main.py:11`, then delete `secret/token.json` and re-run.

## Roadmap

See `docs/claude-api-integration.md` for detailed feature specifications.

**Phase 1** (Current): Gmail integration and email retrieval
**Phase 2** (Next): Claude API integration for transaction extraction
**Phase 3**: Google Sheets integration for automated logging
**Phase 4**: Enhanced features (categories, multi-language, exports)

## Project Structure

```
.
├── main.py                           # Main application
├── secret/                           # Credentials (gitignored)
│   ├── credentials.json              # OAuth2 client credentials
│   └── token.json                    # User access tokens (auto-generated)
├── docs/
│   ├── design/user-diagram.jpeg      # System workflow diagram
│   └── claude-api-integration.md     # Feature specifications
├── CLAUDE.md                         # Claude Code guidance
└── README.md                         # This file
```

## Security Notes

- Never commit files in `secret/` directory to version control
- `credentials.json` and `token.json` contain sensitive authentication data
- The `.gitignore` is configured to exclude the `secret/` directory

## Troubleshooting

**Authentication errors**: Delete `secret/token.json` and re-authenticate

**No emails found**: Check that your bank sends emails matching the search phrases

**Wrong timezone**: Emails are filtered by local system time (currently Asia/Jakarta)
