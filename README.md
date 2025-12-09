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

### 4. Configure Google Sheets API

1. In [Google Cloud Console](https://console.cloud.google.com/), enable Google Sheets API
2. Create new OAuth 2.0 credentials (Desktop application) for Sheets
3. Download credentials and save as `secret/sheets_credentials.json`
4. Configure environment variables (choose one method):

   **Option A: Using .env file** (Recommended)

   Create a `.env` file in the project root:
   ```bash
   SPREADSHEET_ID=your-spreadsheet-id-here
   SHEET_NAME=Transactions  # Optional, defaults to 'Transactions'
   COLUMN_DATE=B            # Optional, defaults to 'B'
   COLUMN_AMOUNT=C          # Optional, defaults to 'C'
   COLUMN_REMARK=D          # Optional, defaults to 'D'
   ```

   **Option B: Export environment variables**

   ```bash
   export SPREADSHEET_ID="your-spreadsheet-id-here"
   export SHEET_NAME="Transactions"  # Optional, defaults to 'Transactions'
   export COLUMN_DATE="B"            # Optional, defaults to 'B'
   export COLUMN_AMOUNT="C"          # Optional, defaults to 'C'
   export COLUMN_REMARK="D"          # Optional, defaults to 'D'
   ```

**Finding your Spreadsheet ID**:
- Open your Google Sheet
- The ID is in the URL: `https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit`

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

## Automated Scheduling

The system includes automated scheduling with catch-up mechanisms to ensure no transactions are missed.

### Features

- **Automatic Execution**: Runs daily at 6 PM (18:00) using macOS launchd
- **Catch-up Mechanism**: Automatically processes missed dates if system was down
- **Retry Logic**: Retries failed executions with exponential backoff
- **Lock Mechanism**: Prevents concurrent executions
- **State Tracking**: Maintains last successful execution date

### Setup Scheduler (macOS)

```bash
# Install and start the scheduler
./setup_scheduler.sh install

# Check status
./setup_scheduler.sh status

# View logs
./setup_scheduler.sh logs

# Uninstall
./setup_scheduler.sh uninstall
```

### Test Automation

Run comprehensive tests to validate scheduler functionality:

```bash
# Run all tests
python3 test_scheduler.py

# Run specific test
python3 test_scheduler.py TestScheduler.test_missed_multiple_days

# Verbose output
python3 test_scheduler.py -v
```

**Test Coverage**:
- Normal execution (first run)
- Missed single day catch-up
- Missed multiple days (5+ days)
- Concurrent execution prevention
- State persistence and lock mechanism

### Catch-up Example

If the system is down for 3 days:
```
Last execution: Dec 5
System down: Dec 6-8
Run on Dec 9 → Automatically processes Dec 6, 7, 8, 9
```

### Manual Execution

You can still run manually anytime:

```bash
python main.py
```

The script will automatically detect and process any missed dates.

### Changing Schedule

Edit `com.user.expense-tracker.plist` to change execution time:

```xml
<key>StartCalendarInterval</key>
<dict>
    <key>Hour</key>
    <integer>18</integer>  <!-- Change to desired hour (24-hour format) -->
    <key>Minute</key>
    <integer>0</integer>
</dict>
```

Then restart the scheduler:

```bash
./setup_scheduler.sh restart
```

### Monitoring

**View current state**:
```bash
cat state/last_execution.json
```

**View logs**:
```bash
tail -f logs/launchd.log
```

**Check if scheduler is running**:
```bash
./setup_scheduler.sh status
```

## How It Works

The system follows this workflow (see `docs/design/user-diagram.jpeg` for visual):

1. **User makes payment** → Bank system processes transaction
2. **Bank sends notification** → Transaction email arrives in Gmail
3. **Script searches Gmail** → Queries emails with specific phrases and today's date
4. **Emails retrieved** → Fetches full message body with HTML parsing
5. **AI extraction** → Claude API extracts amount and description from email body
6. **Data storage** → Transactions logged to Google Sheets (columns B, C, D)

### Architecture

**Modular application** with separation of concerns:

- **`config.py`** - Configuration and credential management
- **`gmail_client.py`** - Gmail API operations
  - `get_gmail_service()` - OAuth2 authentication
  - `fetch_messages_for_date()` - Query emails for specific date
  - `get_message_body()` - Extract HTML content with class `.body`
  - `get_message_metadata()` - Fetch email headers
- **`claude_client.py`** - Claude API integration
  - `create_claude_client()` - Initialize Anthropic client
  - `extract_transaction_data()` - Extract amount and remark using Claude 3.5 Haiku
- **`sheets_client.py`** - Google Sheets API integration
  - `get_sheets_service()` - OAuth2 authentication for Sheets
  - `parse_email_date()` - Format email date as dd/mm/yyyy
  - `find_last_row()` - Detect last row with data
  - `write_transactions()` - Batch write to columns B, C, D
  - `save_transactions_backup()` - Create JSON backup on failure
- **`state_manager.py`** - Execution state tracking
  - `get_last_execution_date()` - Read last processed date
  - `update_last_execution_date()` - Save processed date
  - `get_missed_dates()` - Calculate dates to catch up
  - `acquire_lock()` / `release_lock()` - Prevent concurrent runs
- **`main.py`** - Orchestration
  - Coordinates Gmail, Claude, and Sheets clients
  - Implements catch-up logic for missed dates
  - Retry mechanism with exponential backoff
  - Accumulates transactions and batch writes to Sheets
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

### Changing Column Mapping

To use different columns in your spreadsheet, set the environment variables:
```bash
export COLUMN_DATE="A"    # Change date column
export COLUMN_AMOUNT="B"  # Change amount column
export COLUMN_REMARK="C"  # Change remark column
```

The default mapping is B (date), C (amount), D (remark).

## Roadmap

**Phase 1** (✓ Completed): Gmail integration and email retrieval
**Phase 2** (✓ Completed): Claude API integration for transaction extraction
**Phase 3** (✓ Completed): Google Sheets integration for automated logging
**Phase 4** (Next): Enhanced features (categories, multi-language, exports)

## Project Structure

```
.
├── main.py                           # Main orchestration
├── config.py                         # Configuration management
├── gmail_client.py                   # Gmail API client
├── claude_client.py                  # Claude API client
├── sheets_client.py                  # Google Sheets API client
├── requirements.txt                  # Python dependencies
├── .env.example                      # Environment variables template
├── .env                              # Environment variables (gitignored)
├── secret/                           # Credentials (gitignored)
│   ├── credentials.json              # Gmail OAuth2 credentials
│   ├── token.json                    # Gmail access tokens (auto-generated)
│   ├── sheets_credentials.json       # Sheets OAuth2 credentials
│   ├── sheets_token.json             # Sheets access tokens (auto-generated)
│   └── anthropic_api_key.txt         # Anthropic API key
├── backup/                           # Transaction backups (gitignored)
│   └── *_transactions_backup.json    # Timestamped backup files
├── docs/
│   ├── design/user-diagram.jpeg      # System workflow diagram
│   ├── issues/claude-api-integration.md      # Claude API feature specs
│   └── issues/google-sheets-integration.md   # Sheets API feature specs
├── CLAUDE.md                         # Claude Code guidance
└── README.md                         # This file
```

## Security Notes

- Never commit files in `secret/` directory to version control
- Never commit `.env` file - it contains sensitive configuration
- All credential files (`credentials.json`, `token.json`, `sheets_credentials.json`, `sheets_token.json`, `anthropic_api_key.txt`) contain sensitive authentication data
- The `.gitignore` is configured to exclude the `secret/` directory, `.env` file, and backup JSON files
- API keys and spreadsheet IDs should never be hardcoded in source code

## Troubleshooting

**Gmail authentication errors**: Delete `secret/token.json` and re-authenticate

**Sheets authentication errors**: Delete `secret/sheets_token.json` and re-authenticate

**Claude API errors**: Verify `secret/anthropic_api_key.txt` exists and contains valid API key

**Sheets write errors**: Verify `SPREADSHEET_ID` environment variable is set correctly and you have edit access to the spreadsheet

**No emails found**: Check that your bank sends emails matching the search phrases

**Wrong timezone**: Emails are filtered by local system time (currently Asia/Jakarta)

**Transaction extraction shows "Not found"**: The email body may not contain transaction data in expected format, or Claude API failed to parse it

**Backup JSON files created**: This indicates Sheets write failed - check your credentials and spreadsheet ID, then re-run the script

**Missing dependencies**: Run `pip install -r requirements.txt` to install all required packages
