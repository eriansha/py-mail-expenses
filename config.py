"""Configuration and credential management."""
import os
import os.path

# Gmail API scopes
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# Credential paths
GMAIL_CREDENTIALS_PATH = "secret/credentials.json"
GMAIL_TOKEN_PATH = "secret/token.json"
ANTHROPIC_API_KEY_PATH = "secret/anthropic_api_key.txt"


def get_anthropic_api_key():
    """Load Anthropic API key from secret directory or environment."""
    if os.path.exists(ANTHROPIC_API_KEY_PATH):
        with open(ANTHROPIC_API_KEY_PATH, 'r') as f:
            return f.read().strip()

    # Fallback to environment variable
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        raise ValueError(
            f"Anthropic API key not found. "
            f"Create {ANTHROPIC_API_KEY_PATH} or set ANTHROPIC_API_KEY env var"
        )
    return api_key
