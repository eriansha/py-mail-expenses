"""Main script to fetch expense emails and extract transaction data."""
import sys
import time
from datetime import datetime

from gmail_client import (
    get_gmail_service,
    fetch_messages_for_date,
    get_message_metadata,
    get_message_body
)
from claude_client import create_claude_client, extract_transaction_data
from sheets_client import (
    get_sheets_service,
    parse_email_date,
    write_transactions,
    save_transactions_backup
)
from state_manager import (
    acquire_lock,
    release_lock,
    get_missed_dates,
    update_last_execution_date
)

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds


def display_transaction(metadata, transaction):
    """Display formatted transaction information."""
    print("=" * 50)
    print(f"From    : {metadata['from']}")
    print(f"Date    : {metadata['date']}")
    print(f"Subject : {metadata['subject']}")
    print(f"Snippet : {metadata['snippet']}")

    # Display extracted transaction data
    amount = transaction.get("amount", {})
    remark = transaction.get("remark")

    if amount.get("value") is not None:
        currency = amount.get('currency', '')
        value = amount.get('value', 'N/A')
        print(f"Amount  : {currency} {value}")
    else:
        print("Amount  : Not found")

    if remark:
        print(f"Remark  : {remark}")
    else:
        print("Remark  : Not found")

    print("=" * 50)
    print()


def process_date(gmail_service, claude_client, sheets_service, target_date):
    """Process all transactions for a specific date.

    Args:
        gmail_service: Gmail API service
        claude_client: Claude API client
        sheets_service: Google Sheets API service
        target_date: datetime.date object

    Returns:
        True if successful, False otherwise
    """
    date_str = target_date.strftime("%Y-%m-%d")
    print(f"\n{'='*60}")
    print(f"Processing date: {date_str}")
    print(f"{'='*60}\n")

    # Fetch messages for this date
    messages = fetch_messages_for_date(gmail_service, target_date)

    if not messages:
        print(f"No matching emails found for {date_str}.")
        return True  # Success - just no data

    print(f"Found {len(messages)} message(s) for {date_str}\n")

    # Accumulate transactions
    transactions = []

    # Process each message
    # Reverse the order because Gmail API does not provide sorting
    # so it fetches from the latest message first
    for msg in reversed(messages):
        message_id = msg["id"]

        # Get metadata
        metadata = get_message_metadata(gmail_service, message_id)

        # Get full body
        body = get_message_body(gmail_service, message_id)

        # Extract transaction data using Claude
        transaction = extract_transaction_data(body, claude_client)

        # Display results
        display_transaction(metadata, transaction)

        # Prepare transaction for Sheets
        amount_value = transaction.get("amount", {}).get("value")
        remark = transaction.get("remark")
        # Add automation tag to remark
        remark_with_tag = f"{remark} [AUTOMATION]" if remark else "N/A [AUTOMATION]"

        # Parse date from email header
        email_date = metadata.get("date", "")
        formatted_date = parse_email_date(email_date)

        # Create transaction object
        transaction_obj = {
            "date": formatted_date,
            "amount": amount_value if amount_value is not None else "",
            "remark": remark_with_tag
        }

        transactions.append(transaction_obj)

    print(f"\nProcessed {len(transactions)} transaction(s) for {date_str}.")

    # Write to Google Sheets
    if transactions:
        try:
            success = write_transactions(sheets_service, transactions)

            if not success:
                print(f"\nFailed to write to Google Sheets for {date_str}.")
                print("Saving transactions to backup file...")
                backup_file = save_transactions_backup(transactions)
                if backup_file:
                    print(f"Transaction data saved to {backup_file}")
                return False

            return True

        except Exception as e:
            print(f"\nError during Sheets write for {date_str}: {e}")
            print("Saving transactions to backup file...")
            backup_file = save_transactions_backup(transactions)
            if backup_file:
                print(f"Transaction data saved to {backup_file}")
            return False

    return True


def main_with_catchup():
    """Main execution with catch-up logic for missed dates."""
    # Try to acquire lock
    lock = acquire_lock()
    if not lock:
        print("Another instance is already running. Exiting.")
        return 1

    try:
        # Initialize clients
        print("Initializing API clients...")
        gmail_service = get_gmail_service()
        claude_client = create_claude_client()
        sheets_service = get_sheets_service()

        # Get dates to process
        dates_to_process = get_missed_dates()

        if not dates_to_process:
            print("No dates to process. Already up to date.")
            return 0

        print(f"\nDates to process: {len(dates_to_process)}")
        for d in dates_to_process:
            print(f"  - {d.strftime('%Y-%m-%d')}")

        # Process each date with retry
        for target_date in dates_to_process:
            retry_count = 0
            success = False

            while retry_count < MAX_RETRIES and not success:
                if retry_count > 0:
                    print(f"\nRetry {retry_count}/{MAX_RETRIES} for {target_date}...")
                    time.sleep(RETRY_DELAY * (2 ** (retry_count - 1)))  # Exponential backoff

                try:
                    success = process_date(
                        gmail_service,
                        claude_client,
                        sheets_service,
                        target_date
                    )
                except Exception as e:
                    print(f"Error processing {target_date}: {e}")
                    success = False

                retry_count += 1

            if success:
                # Update state after successful processing
                update_last_execution_date(target_date)
                print(f"\n✓ Successfully processed {target_date.strftime('%Y-%m-%d')}")
            else:
                print(f"\n✗ Failed to process {target_date.strftime('%Y-%m-%d')} after {MAX_RETRIES} retries")
                print(f"Will retry this date on next execution.")
                # Don't update state - will retry next time
                return 1

        print(f"\n{'='*60}")
        print("All dates processed successfully!")
        print(f"{'='*60}\n")
        return 0

    finally:
        release_lock(lock)


def main():
    """Main execution flow (backward compatibility wrapper)."""
    return main_with_catchup()


if __name__ == "__main__":
    sys.exit(main())
