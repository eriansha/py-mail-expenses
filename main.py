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
    # Initialize clients
    gmail_service = get_gmail_service()
    claude_client = create_claude_client()

    # Fetch today's messages
    messages = fetch_todays_messages(gmail_service)

    if not messages:
        print("No matching emails found for today.")
        return

    print(f"Found {len(messages)} message(s):\n")

    # Process each message
    processed_count = 0
    for msg in messages:
        message_id = msg["id"]

        # Get metadata
        metadata = get_message_metadata(gmail_service, message_id)

        # Get full body
        body = get_message_body(gmail_service, message_id)

        # Extract transaction data using Claude
        transaction = extract_transaction_data(body, claude_client)

        # Display results
        display_transaction(metadata, transaction)

        processed_count += 1

    print(f"Processed {processed_count} transaction(s).")


if __name__ == "__main__":
    main()
