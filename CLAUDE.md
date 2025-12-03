# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Automated personal expense tracking system that extracts transaction data from bank notification emails and stores them in Google Sheets.

**Current State**: Modular application with Claude API integration for transaction extraction. Fetches emails, extracts transaction amounts and remarks using AI, and displays results.

**Target State**: Full workflow shown in `docs/design/user-diagram.jpeg` with automated Google Sheets logging.

## Setup and Authentication

The project uses two API services:

**Gmail API** (Google OAuth2):
- `secret/credentials.json` - OAuth2 client credentials (obtained from Google Cloud Console)
- `secret/token.json` - User access/refresh tokens (auto-generated after first auth)
- If modifying `GMAIL_SCOPES` in config.py, delete `secret/token.json` to re-authenticate

**Claude API** (Anthropic):
- `secret/anthropic_api_key.txt` - API key from Anthropic Console
- Alternatively can be set as `ANTHROPIC_API_KEY` environment variable

## Running the Application

```bash
pip install -r requirements.txt
python main.py
```

No additional build or test infrastructure is currently set up.

## System Workflow

The automated expense tracking workflow (see `docs/design/user-diagram.jpeg` for visual):

1. **User → Bank System**: User makes payment or transfer
2. **Bank System → Gmail**: Bank sends transaction notification email
3. **Script → Gmail**: Daily expense tracking script searches for transaction emails with specific phrases
4. **Gmail → Script**: Returns list of matching transaction emails
5. **Script → Claude API**: Sends email body for extraction ✓ *Implemented*
   - Extracts HTML content with class `.body`
   - Sends to Claude 3.5 Haiku
   - Extracts transaction amount (value + currency) and remark
   - Returns structured transaction data
6. **Script → Google Sheets**: Stores transaction data *Planned*
   - Logs amount, remark, and date
   - Receives confirmation of saved data

**Alternative Flow**: If no transaction emails are found, script notifies and completes without further processing.

## Code Architecture

**Modular Implementation** - Separation of concerns across multiple files:

### 1. Configuration Module (`config.py`)
- Constants for API scopes and credential paths
- `get_anthropic_api_key()` - Loads API key from file or environment variable

### 2. Gmail Client Module (`gmail_client.py`)
- `get_gmail_service()` - OAuth2 authentication and token management
- `build_today_query()` - Constructs date-filtered queries for Indonesian payment phrases
- `fetch_todays_messages()` - Searches Gmail and returns matching messages
- `get_message_metadata()` - Retrieves email headers (From, Date, Subject, Snippet)
- `get_message_body()` - Fetches full email body and extracts HTML element with class `.body` using BeautifulSoup
- **Key Implementation**: Uses BeautifulSoup to parse HTML and target specific content (class `.body`)

### 3. Claude Client Module (`claude_client.py`)
- `create_claude_client()` - Initializes Anthropic client with API key
- `extract_transaction_data()` - Sends email body to Claude 3.5 Haiku
  - Prompts Claude to extract transaction amount (value + currency) and remark
  - Returns structured JSON: `{amount: {value, currency}, remark}`
  - Handles errors gracefully (returns null values on failure)

### 4. Main Orchestrator (`main.py`)
- `display_transaction()` - Formats and prints transaction information
- `main()` - Coordinates the workflow:
  1. Initialize Gmail and Claude clients
  2. Fetch today's messages
  3. For each message: get metadata, get body, extract transaction data
  4. Display results

**Implementation Notes**:
- Search phrases: "Kamu telah melakukan transfer" OR "Kamu telah membayar"
- Timezone: Local system time (Asia/Jakarta context)
- Date filter: `after:today before:tomorrow`
- HTML parsing: Targets element with class `.body` (known email structure)

**Missing Components** (see `docs/issues/claude-api-integration.md`):
- Google Sheets API integration for storing transaction data

## Key Dependencies

**Installed** (see `requirements.txt`):
- `google-auth-oauthlib` - OAuth2 authentication flow
- `google-auth` - Credentials management
- `google-api-python-client` - Gmail API client
- `anthropic` - Claude API SDK for transaction data extraction
- `beautifulsoup4` - HTML parsing for email body extraction

**Planned**:
- Google Sheets API (via `google-api-python-client`) - For storing transaction records

## Locale Considerations

The search query is tailored for Indonesian banking emails. When modifying search terms in `build_today_query()`, consider that the date filtering uses local system time.
