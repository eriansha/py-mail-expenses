"""Claude API client for extracting transaction data from emails."""
import json
from anthropic import Anthropic

from config import get_anthropic_api_key


def create_claude_client():
    """Initialize and return Anthropic client."""
    api_key = get_anthropic_api_key()
    return Anthropic(api_key=api_key)


def extract_transaction_data(message_body, claude_client):
    """Use Claude API to extract transaction amount and remark from message body.

    Args:
        message_body: Email body text (extracted from HTML .body element)
        claude_client: Anthropic client instance

    Returns:
        Dictionary with transaction data: {amount: {value, currency}, remark}
        Returns null values if extraction fails or data not found
    """
    prompt = f"""Extract the transaction information from this email message.

Email content:
{message_body}

Please extract:
1. Transaction amount (numerical value and currency like IDR, USD, etc.)
2. Transaction remark/description (merchant name, recipient, or purchase description)

Return ONLY a JSON object with this exact structure:
{{
  "amount": {{
    "value": <number>,
    "currency": "<currency_code>"
  }},
  "remark": "<description>"
}}

If you cannot find the amount or remark, use null for that field.
"""

    try:
        message = claude_client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=500,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text.strip()

        # Strip markdown code block wrapper if present
        if response_text.startswith("```"):
            # Remove first line (```json or ```) and last line (```)
            lines = response_text.split("\n")
            response_text = "\n".join(lines[1:-1]).strip()

        # Parse JSON response
        transaction_data = json.loads(response_text)
        return transaction_data

    except Exception as e:
        # FR-6: Handle API errors gracefully
        print(f"Error extracting transaction data: {e}")
        return {
            "amount": {"value": None, "currency": None},
            "remark": None
        }
