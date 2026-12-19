import json
import os
import re
import sys
import uuid
import urllib.request
import urllib.parse

from pathlib import Path


# GitHub Issue Form fields
FIELDS = {
    "Environment": "environment",
    "Consumer name": "consumer_name",
    "Consumer display name": "consumer_display_name",
    "Consumer type": "consumer_type",
    "OAuth custom ID": "custom_id",
    "Group action": "group_action",
    "Group name (for create)": "group_name",
    "Existing Consumer Group": "existing_group"
}

ENVIRONMENTS = ("dev", "qa", "preprod", "prod")


# --------------------------------------------------
# 1. Parse GitHub Issue
# --------------------------------------------------

def parse(body):
    out = {}

    for label, key in FIELDS.items():
        pattern = (
            r"(?m)^### "
            + re.escape(label)
            + r"\s*\n+([^\n]+)"
        )

        match = re.search(pattern, body)

        value = match.group(1).strip() if match else ""

        out[key] = (
            "" if value == "_No response_" else value
        )

    return out


# --------------------------------------------------
# 2. Get existing Consumer Group UUID from Konnect
# --------------------------------------------------

def get_existing_group_id(gateway_id, group_name):

    token = os.environ.get("KONNECT_TOKEN", "")
    base_url = os.environ.get(
        "KONNECT_SERVER_URL", ""
    ).rstrip("/")

    if not token:
        raise ValueError("KONNECT_TOKEN is missing")

    if not base_url.startswith("https://"):
        raise ValueError(
            "KONNECT_SERVER_URL must be a valid HTTPS URL"
        )

    url = (
        f"{base_url}/v1/ai-gateways/"
        f"{urllib.parse.quote(gateway_id, safe='')}"
        "/consumer-groups"
    )

    matches = []
    visited = set()

    while url:

        if url in visited:
            raise ValueError(
                "Consumer Group pagination loop detected"
            )

        visited.add(url)

        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json"
            }
        )

        with urllib.request.urlopen(
            request,
            timeout=30
        ) as response:
            result = json.load(response)

        groups = result.get("data")

        if not isinstance(groups, list):
            raise ValueError(
                "Invalid Consumer Group API response"
            )

        for group in groups:
            if group.get("name") == group_name
