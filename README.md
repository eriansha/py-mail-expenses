# Personal Expense Tracker from Email

Automated expense tracking system that monitors Gmail for bank transaction notifications and extracts transaction details for personal finance management.

## Overview

This tool automatically tracks your daily expenses by:
- Monitoring your Gmail inbox for payment notification emails
- Extracting transaction amounts and descriptions using AI
- Logging expenses to Google Sheets for easy tracking and analysis

**Current Status**: v0.2 - Claude API integration for automatic transaction extraction from emails.

## Features

### Currently Available
- Gmail API integration with OAuth2 authentication
- Daily search for Indonesian banking transaction emails
- **AI-powered extraction of transaction amounts and descriptions using Claude API**
- Full message body retrieval and HTML parsing
- Modular code structure for easy maintenance
- Searches for phrases: "Kamu telah melakukan transfer" and "Kamu telah membayar"

### Planned Features
- Automatic logging to Google Sheets
- Support for multiple languages and banking providers
- Transaction categorization
- Historical data export

## Prerequisites

- Python 3.7+
- Gmail account
- Google Cloud Project with Gmail API enabled
- OAuth2 credentials from Google Cloud Console
- **Anthropic API key** (for Claude API access)

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually install:
```bash
pip install google-auth-oauthlib google-auth google-api-python-client anthropic beautifulsoup4
```

### 2. Configure Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop application)
5. Download credentials JSON file
6. Place it as `secret/credentials.json`

### 3. Configure Claude API

1. Get an API key from [Anthropic Console](https://console.anthropic.com/)
2. Create `secret/anthropic_api_key.txt` and paste your API key
   ```bash
   mkdir -p secret
   echo "your-api-key-here" > secret/anthropic_api_key.txt
   ```

   Alternatively, set as environment variable:
   ```bash
   export ANTHROPIC_API_KEY="your-api-key-here"
   ```

## Usage

Run the script to fetch today's transaction emails:

```bash
python main.py
```

On first run, it will:
1. Open your browser for Gmail authentication
2. Generate `secret/token.json` for subsequent runs
3. Fetch matching transaction emails from today
4. **Extract transaction amounts and remarks using Claude API**
5. Display results with transaction details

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
4. **Emails retrieved** → Fetches full message body with HTML parsing
5. **AI extraction** → Claude API extracts amount and description from email body
6. **(Planned) Data storage** → Transaction logged to Google Sheets

### Architecture

**Modular application** with separation of concerns:

- **`config.py`** - Configuration and credential management
- **`gmail_client.py`** - Gmail API operations
  - `get_gmail_service()` - OAuth2 authentication
  - `fetch_todays_messages()` - Query emails
  - `get_message_body()` - Extract HTML content with class `.body`
  - `get_message_metadata()` - Fetch email headers
- **`claude_client.py`** - Claude API integration
  - `create_claude_client()` - Initialize Anthropic client
  - `extract_transaction_data()` - Extract amount and remark using Claude 3.5 Haiku
- **`main.py`** - Orchestration
  - Coordinates Gmail and Claude clients
  - Formats and displays results

### Locale Settings

Currently configured for:
- Indonesian banking emails
- Asia/Jakarta timezone
- Search phrases: "Kamu telah melakukan transfer" OR "Kamu telah membayar"

To modify for other regions, edit the query in `build_today_query()` function.

## Configuration

### Modifying Search Phrases

Edit `gmail_client.py` in the `build_today_query()` function to customize search terms:

```python
query = (
  f'"Your custom phrase" OR "Another phrase" '
  f'after:{today_str} before:{tomorrow_str}'
)
```

### Changing API Scopes

If you need different Gmail permissions, modify `GMAIL_SCOPES` in `config.py`, then delete `secret/token.json` and re-run.

## Roadmap

See `docs/issues/claude-api-integration.md` for detailed feature specifications.

**Phase 1** (✓ Completed): Gmail integration and email retrieval
**Phase 2** (✓ Completed): Claude API integration for transaction extraction
**Phase 3** (Next): Google Sheets integration for automated logging
**Phase 4**: Enhanced features (categories, multi-language, exports)

## Project Structure

```
.
├── main.py                           # Main orchestration
├── config.py                         # Configuration management
├── gmail_client.py                   # Gmail API client
├── claude_client.py                  # Claude API client
├── requirements.txt                  # Python dependencies
├── secret/                           # Credentials (gitignored)
│   ├── credentials.json              # OAuth2 client credentials
│   ├── token.json                    # User access tokens (auto-generated)
│   └── anthropic_api_key.txt         # Anthropic API key
├── docs/
│   ├── design/user-diagram.jpeg      # System workflow diagram
│   └── issues/claude-api-integration.md  # Feature specifications
├── CLAUDE.md                         # Claude Code guidance
└── README.md                         # This file
```

## Security Notes

- Never commit files in `secret/` directory to version control
- `credentials.json`, `token.json`, and `anthropic_api_key.txt` contain sensitive authentication data
- The `.gitignore` is configured to exclude the `secret/` directory
- API keys should never be hardcoded in source code

## Troubleshooting

**Gmail authentication errors**: Delete `secret/token.json` and re-authenticate

**Claude API errors**: Verify `secret/anthropic_api_key.txt` exists and contains valid API key

**No emails found**: Check that your bank sends emails matching the search phrases

**Wrong timezone**: Emails are filtered by local system time (currently Asia/Jakarta)

**Transaction extraction shows "Not found"**: The email body may not contain transaction data in expected format, or Claude API failed to parse it

**Missing dependencies**: Run `pip install -r requirements.txt` to install all required packages
