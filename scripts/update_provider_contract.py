import json
import os
import re
import sys
from pathlib import Path

# Supported environments
ENVIRONMENTS = {
    "DEV": "dev",
    "QA": "qa",
    "PREPROD": "preprod",
    "PROD": "prod"
}

# Supported provider types
PROVIDER_TYPES = {
    "openai",
    "azure",
    "bedrock",
    "gemini",
    "anthropic",
    "cohere",
    "mistral",
    "llama"
}

# Authentication compatibility
AUTH_TYPES = {
    "openai": {"basic"},
    "azure": {"basic", "azure"},
    "bedrock": {"basic", "aws"},
    "gemini": {"basic", "gcp"},
    "anthropic": {"basic"},
    "cohere": {"basic"},
    "mistral": {"basic"},
    "llama": {"basic"}
}


def parse_issue(body):
    """
    Parse GitHub Issue Form fields.
    """

    fields = {}

    pattern = r"### ([^\n]+)\n+([^\n#]+)"

    for label, value in re.findall(pattern, body):
        fields[label.strip()] = value.strip()

    return fields


def required(fields, key):
    value = fields.get(key, "").strip()

    if not value or value in {"_No response_", "None"}:
        raise ValueError(f"Missing required field: {key}")

    return value


def update_provider(root, issue_body):

    fields = parse_issue(issue_body)

    environment = required(fields, "Environment").upper()
    display_name = required(fields, "Display Name")
    provider_name = required(fields, "Provider Name")
    provider_type = required(fields, "Provider Type").lower()
    auth_type = required(fields, "Authentication Type").lower()

    header_name = fields.get("Header Name", "").strip()
    secret_name = fields.get("GitHub Secret Name", "").strip()

    # Validate environment
    if environment not in ENVIRONMENTS:
        raise ValueError(f"Invalid environment: {environment}")

    # Validate provider type
    if provider_type not in PROVIDER_TYPES:
        raise ValueError(f"Unsupported provider: {provider_type}")

    # Validate authentication type
    if auth_type not in AUTH_TYPES[provider_type]:
        raise ValueError(
            f"Authentication '{auth_type}' is not supported "
            f"for provider '{provider_type}'"
        )

    # Build provider configuration
    auth = {
        "type": auth_type
    }

    if auth_type == "basic":

        if not header_name:
            raise ValueError("Header Name is required")

        if not secret_name:
            raise ValueError("GitHub Secret Name is required")

        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", secret_name):
            raise ValueError("Invalid GitHub Secret Name")

        auth["headers"] = [
            {
                "name": header_name,
                "value": "${" + secret_name + "}"
            }
        ]

    provider = {
        "display_name": display_name,
        "name": provider_name,
        "type": provider_type,
        "config": {
            "auth": auth
        }
    }

    # Environment-specific JSON
    env = ENVIRONMENTS[environment]

    file_path = (
        root
        / "environments"
        / env
        / "providers.json"
    )

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Read existing providers
    if file_path.exists():
        data = json.loads(
            file_path.read_text(encoding="utf-8")
        )
    else:
        data = {"providers": []}

    if not isinstance(data, dict) or not isinstance(
        data.get("providers"), list
    ):
        raise ValueError("Invalid providers.json structure")

    # Prevent duplicate provider names
    for existing in data["providers"]:

        if existing.get("name") == provider_name:
            raise ValueError(
                f"Provider '{provider_name}' already exists "
                f"in {environment}"
            )

    # Add new provider
    data["providers"].append(provider)

    # Save JSON
    file_path.write_text(
        json.dumps(data, indent=2) + "\n",
        encoding="utf-8"
    )

    print(f"Provider added: {provider_name}")
    print(f"Provider type: {provider_type}")
    print(f"Environment: {environment}")
    print(f"Updated file: {file_path}")


if __name__ == "__main__":

    try:
        root = Path(".").resolve()

        issue_body_file = os.environ["ISSUE_BODY_FILE"]

        issue_body = Path(issue_body_file).read_text(
            encoding="utf-8"
        )

        update_provider(root, issue_body)

    except (ValueError, KeyError, OSError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
