# Google Sheets Integration for Transaction Logging

## Overview

Integrate Google Sheets API with the expense tracker to automatically log extracted transaction data to a specified spreadsheet. Transactions should be written to the spreadsheet after all emails have been processed and transaction data extracted via Claude API.

## Problem Statement

Currently, the system extracts transaction data (amount, remark) from Gmail messages using Claude API but only displays results to the console. To provide persistent expense tracking and analysis, transactions need to be automatically logged to Google Sheets in a structured format.

## Assumptions

- Target spreadsheet already exists in user's Google Drive
- User can specify spreadsheet ID, sheet name, and target columns
- Transaction data is stored in memory until all emails are processed
- Writing to sheets happens as a batch operation after all extractions complete

## Requirements (EARS Notation)

### Functional Requirements

#### FR-1: Transaction Data Accumulation
**WHEN** the system extracts transaction data from each email, **THEN** the system shall store the extracted transaction data in a collection/list of transaction objects.

#### FR-2: Batch Write After Processing
**WHEN** all emails have been processed and transaction data extracted, **THEN** the system shall write all accumulated transactions to Google Sheets in a single batch operation.

#### FR-3: Spreadsheet Configuration
**WHEN** the system initializes, **THEN** the system shall load spreadsheet configuration including:
- Spreadsheet ID
- Sheet name (tab name within the spreadsheet)
- Target columns for each field

#### FR-4: Last Row Detection
**WHEN** the system prepares to write transactions to Google Sheets, **THEN** the system shall:
- Determine the last row with data in the specified columns
- Append new transaction records starting from the next empty row

#### FR-5: Transaction Date Formatting
**WHEN** writing transaction date to column B, **THEN** the system shall:
- Parse the email date from the "Date" header
- Format the date as `dd/mm/yyyy`
- Write to column B of the target row

#### FR-6: Transaction Amount Formatting
**WHEN** writing transaction amount to column C, **THEN** the system shall:
- Extract only the numerical value from the transaction data
- Exclude currency code (IDR, USD, etc.)
- Write as a number to column C of the target row

#### FR-7: Transaction Remark Writing
**WHEN** writing transaction remark to column D, **THEN** the system shall:
- Use the extracted remark/description from Claude API
- Write as plain text to column D of the target row

#### FR-8: Successful Write Confirmation
**WHEN** transactions are successfully written to Google Sheets, **THEN** the system shall:
- Display confirmation message with number of transactions logged
- Show the range of cells updated (e.g., "B5:D7")

#### FR-9: API Error Handling
**IF** Google Sheets API request fails, **THEN** the system shall:
- Log the error message
- Display user-friendly error message
- Do NOT crash the application
- Optionally save transaction data locally for retry

#### FR-10: Missing Transaction Data Handling
**IF** a transaction has missing amount or remark (extraction failed), **THEN** the system shall:
- Write "N/A" or empty string for missing fields
- Still log the transaction with available data
- Include transaction date if available

### Non-Functional Requirements

#### NFR-1: API Authentication
The system shall authenticate with Google Sheets API using OAuth2, following the same credential pattern as Gmail API (credentials in `secret/` directory).

#### NFR-2: Spreadsheet Permissions
The system shall verify write permissions to the target spreadsheet before attempting to write data.

#### NFR-3: Configuration Management
Spreadsheet configuration (ID, sheet name, columns) shall be stored in `config.py` or as environment variables for easy modification.

#### NFR-4: API Scopes
The system shall request minimal required Google Sheets API scopes (spreadsheets write access).

## Technical Considerations

### API Authentication
- Use Google OAuth2 flow similar to Gmail authentication
- Store credentials in `secret/` directory
- Scopes required: `https://www.googleapis.com/auth/spreadsheets`
- May reuse existing `credentials.json` if it includes Sheets scope, otherwise need separate credentials

### Data Structure for Transaction Objects
```python
{
    "date": "03/12/2024",           # Formatted as dd/mm/yyyy
    "amount": 150000,               # Numeric value only
    "remark": "Transfer to John Doe"  # Description text
}
```

### Google Sheets API Operations
- Use `spreadsheets().values().get()` to find last row with data
- Use `spreadsheets().values().append()` or `update()` to write batch data
- Target range format: `SheetName!B:D` (columns B through D)

### Date Parsing
- Email "Date" header format: `"Tue, 3 Dec 2024 10:30:00 +0700"`
- Parse using Python `email.utils.parsedate_to_datetime()` or similar
- Output format: `dd/mm/yyyy` (e.g., "03/12/2024")

### Configuration Example
```python
# In config.py
SPREADSHEET_ID = "your-spreadsheet-id-here"
SHEET_NAME = "Transactions"  # Tab name in spreadsheet
COLUMN_DATE = "B"
COLUMN_AMOUNT = "C"
COLUMN_REMARK = "D"
```

### Batch Write Strategy
1. Accumulate all transactions in a list during email processing
2. After all extractions complete, format data as 2D array:
   ```python
   [
       ["03/12/2024", 150000, "Transfer to John"],
       ["03/12/2024", 50000, "Payment to merchant"]
   ]
   ```
3. Determine starting row (last row + 1)
4. Write to range: `Transactions!B{start_row}:D{end_row}`

## Implementation Checklist

### Code Changes
- [ ] Add Google Sheets API scope to `config.py`
- [ ] Add spreadsheet configuration constants to `config.py`
- [ ] Create `sheets_client.py` module:
  - [ ] `get_sheets_service()` - Authentication
  - [ ] `find_last_row()` - Detect last row with data
  - [ ] `write_transactions()` - Batch write operation
  - [ ] `format_transaction_date()` - Date formatting helper
- [ ] Modify `main.py`:
  - [ ] Create transaction objects list
  - [ ] Accumulate transactions during processing loop
  - [ ] Call sheets writer after all emails processed
- [ ] Update `requirements.txt` (Google Sheets API already in google-api-python-client)

### Documentation Updates
- [ ] Update README.md with Google Sheets setup instructions
- [ ] Update CLAUDE.md to reflect Sheets integration
- [ ] Add configuration section for spreadsheet ID and sheet name

## Success Criteria

1. System successfully authenticates with Google Sheets API
2. All extracted transactions are written to correct columns (B, C, D)
3. Date is formatted as `dd/mm/yyyy` in column B
4. Amount is numeric only (no currency) in column C
5. Remark text is written to column D
6. Transactions append to last row (no overwriting existing data)
7. Batch write completes for all transactions in one API call
8. Error handling prevents data loss on API failures
9. User receives confirmation of successful write with row range

## Dependencies

- `google-api-python-client` - Already installed, includes Sheets API
- `google-auth` and `google-auth-oauthlib` - Already installed
- Python `email.utils` or `datetime` - Built-in for date parsing

## Future Enhancements

- Support for additional columns (category, payment method, etc.)
- Duplicate transaction detection before writing
- Configurable column mapping via config file or environment variables
- Support for multiple spreadsheets (different accounts/budgets)
- Automatic spreadsheet creation if doesn't exist
- Cell formatting (currency format for amount column, date format for date column)
- Conditional formatting rules (highlight large transactions, etc.)
- Summary row with totals/averages
