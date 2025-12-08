"""Main script to fetch expense emails and extract transaction data."""

from gmail_client import (
    get_gmail_service,
    fetch_todays_messages,
    get_message_metadata,
    get_message_body
)
from claude_client import create_claude_client, extract_transaction_data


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


def main():
    """Main execution flow."""
    from sheets_client import (
        get_sheets_service,
        parse_email_date,
        write_transactions,
        save_transactions_backup
    )

    # Initialize clients
    gmail_service = get_gmail_service()
    claude_client = create_claude_client()

    # Fetch today's messages
    messages = fetch_todays_messages(gmail_service)

    if not messages:
        print("No matching emails found for today.")
        return

    print(f"Found {len(messages)} message(s):\n")

    # Accumulate transactions here
    transactions = []

    # Process each message
    # reverse the order because Gmail API does not provide sorting
    # so it fetch from the latest message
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
        remark = f"{transaction.get('remark')} [AUTOMATION]"

        # Parse date from email header
        email_date = metadata.get("date", "")
        formatted_date = parse_email_date(email_date)

        # Create transaction object
        transaction_obj = {
            "date": formatted_date,
            "amount": amount_value if amount_value is not None else "",
            "remark": remark if remark else "N/A"
        }

        transactions.append(transaction_obj)

    print(f"\nProcessed {len(transactions)} transaction(s).")

    # Write to Google Sheets
    if transactions:
        try:
            sheets_service = get_sheets_service()
            success = write_transactions(sheets_service, transactions)

            # Only save backup if write failed
            if not success:
                print("\nFailed to write to Google Sheets.")
                print("Saving transactions to backup file...")
                backup_file = save_transactions_backup(transactions)
                if backup_file:
                    print(f"Transaction data saved to {backup_file}")
                    print("You can manually import this file or re-run the script.")

        except Exception as e:
            print(f"\nError initializing Sheets service: {e}")
            print("Saving transactions to backup file...")
            backup_file = save_transactions_backup(transactions)
            if backup_file:
                print(f"Transaction data saved to {backup_file}")


if __name__ == "__main__":
    main()
