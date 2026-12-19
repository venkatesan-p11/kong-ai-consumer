import json
import os
import re
import sys
import uuid
import urllib.request
import urllib.parse

from pathlib import Path


# --------------------------------------------------
# 1. GitHub Issue Form fields
# --------------------------------------------------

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
# 2. Parse GitHub Issue body
# --------------------------------------------------

def parse(body):

    result = {}

    for label, key in FIELDS.items():

        pattern = (
            r"(?m)^### "
            + re.escape(label)
            + r"\s*\n+([^\n]+)"
        )

        match = re.search(pattern, body)

        value = match.group(1).strip() if match else ""

        result[key] = (
            "" if value == "_No response_" else value
        )

    return result


# --------------------------------------------------
# 3. Retrieve existing Consumer Group UUID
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
            "KONNECT_SERVER_URL must use HTTPS"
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

            data = json.load(response)

        groups = data.get("data")

        if not isinstance(groups, list):
            raise ValueError(
                "Invalid Consumer Group API response"
            )

        # Corrected syntax
        for group in groups:

            if group.get("name") == group_name:
                matches.append(group)

        # Handle pagination
        next_url = (
            data.get("next")
            or (data.get("links") or {}).get("next")
        )

        if next_url:

            url = urllib.parse.urljoin(
                base_url + "/",
                next_url
            )

            parsed_url = urllib.parse.urlparse(url)
            parsed_base = urllib.parse.urlparse(base_url)

            if (
            
