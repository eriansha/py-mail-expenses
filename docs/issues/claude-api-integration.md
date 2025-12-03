# Claude API Integration for Transaction Extraction

## Overview

Integrate Claude API with the existing Gmail expense tracker to automatically extract structured transaction data from email message bodies.

## Problem Statement

Currently, `main.py` only retrieves Gmail message metadata (Subject, Date, From, Snippet). To provide actionable expense tracking, we need to extract specific transaction details from the full message body:
- Transaction remark/description
- Transaction amount

## Requirements (EARS Notation)

### Functional Requirements

#### FR-1: Message Body Retrieval
**WHEN** the system fetches Gmail messages matching today's payment query, **THEN** the system shall retrieve the full message body content instead of only metadata.

#### FR-2: Claude API Integration
**WHEN** a Gmail message body is retrieved, **THEN** the system shall send the message content to Claude API for analysis.

#### FR-3: Transaction Amount Extraction
**WHEN** Claude API analyzes a message body, **THEN** the system shall extract the transaction amount including:
- Numerical value
- Currency (e.g., IDR, USD)

#### FR-4: Transaction Remark Extraction
**WHEN** Claude API analyzes a message body, **THEN** the system shall extract the transaction remark/description (e.g., merchant name, purchase description, recipient).

#### FR-5: Structured Output
**WHEN** transaction data is extracted, **THEN** the system shall return structured data containing:
- Original metadata (From, Date, Subject)
- Transaction amount
- Transaction remark
- Message snippet

#### FR-6: API Error Handling
**IF** Claude API request fails or returns an error, **THEN** the system shall:
- Log the error
- Continue processing remaining messages
- Display available metadata without extracted transaction details

#### FR-7: Missing Data Handling
**IF** Claude API cannot extract transaction amount or remark from a message, **THEN** the system shall indicate missing fields as "Not found" or null in the output.

### Non-Functional Requirements

#### NFR-1: API Credentials Management
The system shall store Claude API credentials securely, following the same pattern as Gmail OAuth credentials (in `secret/` directory).

#### NFR-2: Rate Limiting
The system shall implement appropriate rate limiting to comply with Claude API usage limits.

#### NFR-3: Cost Optimization
**WHERE** message content is lengthy, the system shall truncate or extract relevant portions before sending to Claude API to minimize token usage costs.

## Technical Considerations

### API Authentication
- Requires Anthropic API key
- Store in `secret/anthropic_api_key.txt` or as environment variable
- Follow pattern established for Gmail credentials

### Message Format Handling
- Gmail messages can be plain text, HTML, or multipart
- Claude API should receive clean, readable text
- HTML content needs to be converted to plain text or markdown

### Prompt Engineering
Claude API prompt should:
- Instruct to extract transaction amount and remark
- Specify expected JSON output format
- Handle Indonesian and English text
- Be robust to various email formats from different banks/payment services

### Output Format
```json
{
  "message_id": "...",
  "from": "...",
  "date": "...",
  "subject": "...",
  "snippet": "...",
  "transaction": {
    "amount": {
      "value": 150000,
      "currency": "IDR"
    },
    "remark": "Transfer to John Doe - Lunch payment"
  }
}
```

## Success Criteria

1. System successfully authenticates with Claude API
2. Full message bodies are retrieved from Gmail
3. Transaction amounts are extracted with >90% accuracy
4. Transaction remarks are extracted with meaningful descriptions
5. System handles errors gracefully without crashing
6. Output is structured and machine-readable

## Dependencies

- Anthropic Python SDK (`anthropic`)
- Email parsing libraries (built-in `email` module or `BeautifulSoup` for HTML)
- Existing Gmail API integration (main.py:13-37)

## Future Enhancements

- Support for multiple languages beyond Indonesian
- Transaction categorization (food, transport, utilities, etc.)
- Export to CSV or database
- Date range selection (not just today)
- Duplicate detection
