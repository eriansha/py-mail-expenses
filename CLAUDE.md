# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Automated personal expense tracking system that extracts transaction data from bank notification emails and stores them in Google Sheets.

**Current State**: Basic Gmail fetcher that retrieves payment notification emails and displays metadata.

**Target State**: Full workflow shown in `docs/design/user-diagram.jpeg` with LLM-powered transaction extraction and automated Google Sheets logging.

## Setup and Authentication

The project uses Google OAuth2 for Gmail API access:
- `secret/credentials.json` - OAuth2 client credentials (obtained from Google Cloud Console)
- `secret/token.json` - User access/refresh tokens (auto-generated after first auth)
- If modifying `SCOPES` in main.py:11, delete `secret/token.json` to re-authenticate

## Running the Application

```bash
python main.py
```

No additional build or test infrastructure is currently set up.

## System Workflow (Target Architecture)

The complete automated expense tracking workflow involves six components:

1. **User → Bank System**: User makes payment or transfer
2. **Bank System → Gmail**: Bank sends transaction notification email
3. **Script → Gmail**: Daily expense tracking script searches for transaction emails with specific phrases
4. **Gmail → Script**: Returns list of matching transaction emails
5. **Script → LLM Service**: Sends email data for extraction
   - Collects email content into a list
   - Extracts transaction amount and remark from email text
   - Returns structured transaction data (amount, remark, date)
6. **Script → Google Sheets**: Stores transaction data
   - Logs amount, remark, and date
   - Receives confirmation of saved data

**Alternative Flow**: If no transaction emails are found, script notifies and completes without further processing.

## Code Architecture

**Current Implementation** - Single-file application (`main.py`) with three components:

1. **Authentication** (`get_gmail_service()` at main.py:13)
   - Handles OAuth2 flow
   - Manages token refresh
   - Returns authenticated Gmail API service

2. **Query Building** (`build_today_query()` at main.py:39)
   - Constructs Gmail search queries with date filters
   - Hardcoded to search for Indonesian payment phrases: "Kamu telah melakukan transfer" and "Kamu telah membayar"
   - Uses local timezone (currently Asia/Jakarta context)
   - Date range: `after:today before:tomorrow` to filter today's emails only

3. **Message Retrieval** (`main()` at main.py:66)
   - Fetches messages matching the query
   - Retrieves metadata (Subject, Date, From) for each message
   - Uses `format="metadata"` to avoid fetching full message bodies
   - Helper function `get_message_header()` at main.py:58 extracts header values

**Missing Components** (see `docs/claude-api-integration.md` for requirements):
- LLM integration for extracting transaction amount and remark from email body
- Google Sheets API integration for storing transaction data
- Full message body retrieval (currently only fetches metadata)

## Key Dependencies

**Current**:
- `google-auth-oauthlib` - OAuth2 authentication flow
- `google-auth` - Credentials management
- `google-api-python-client` - Gmail API client

**Planned**:
- `anthropic` - Claude API for transaction data extraction
- Google Sheets API (via `google-api-python-client`) - For storing transaction records

## Locale Considerations

The search query is tailored for Indonesian banking emails. When modifying search terms in `build_today_query()`, consider that the date filtering uses local system time.
