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
                parsed_url.scheme != "https"
                or parsed_url.netloc != parsed_base.netloc
            ):
                raise ValueError(
                    "Unexpected pagination URL"
                )

        else:
            url = None

    if len(matches) == 0:
        raise ValueError(
            f"Consumer Group '{group_name}' "
            "not found in selected AI Gateway"
        )

    if len(matches) > 1:
        raise ValueError(
            f"Multiple Consumer Groups named "
            f"'{group_name}' found"
        )

    group_id = matches[0]["id"]

    uuid.UUID(group_id)

    print(
        f"Existing Consumer Group resolved: {group_name}"
    )

    return group_id


# --------------------------------------------------
# 4. Validate GitHub Issue data
# --------------------------------------------------

def validate(data):

    if data["environment"] not in ENVIRONMENTS:
        raise ValueError("Unsupported environment")

    if data["consumer_type"] not in ("oauth", "api-key"):
        raise ValueError("Invalid Consumer type")

    if data["group_action"] not in (
        "none",
        "create",
        "existing"
    ):
        raise ValueError("Invalid Group action")

    if not data["consumer_name"]:
        raise ValueError("Consumer name required")

    if not data["consumer_display_name"]:
        raise ValueError("Consumer display name required")

    if (
        data["group_action"] == "create"
        and not data["group_name"]
    ):
        raise ValueError("Group name required")

    if (
        data["group_action"] == "existing"
        and data["existing_group"] in ("", "None")
    ):
        raise ValueError(
            "Select an existing Consumer Group"
        )


# --------------------------------------------------
# 5. Update selected environment contract
# --------------------------------------------------

def update(root, body):

    data = parse(body)

    validate(data)

    environment = data["environment"]

    # Read selected environment JSON
    contract_path = (
        root
        / "environments"
        / environment
        / "onboarding.json"
    )

    contract = json.loads(
        contract_path.read_text(encoding="utf-8")
    )

    gateway_id = contract["gateway_id"]

    if gateway_id.startswith("REPLACE_WITH_"):
        raise ValueError(
            f"Configure gateway_id in {contract_path}"
        )

    uuid.UUID(gateway_id)

    # ----------------------------------------------
    # Consumer configuration
    # ----------------------------------------------

    consumer_name = data["consumer_name"]

    consumer = {
        "name": consumer_name,
        "display_name": data["consumer_display_name"],
        "custom_id": data["custom_id"] or None,
        "type": data["consumer_type"],
        "labels": {},
        "managed_by": {},
        "policies": []
    }

    existing_consumer = contract["consumers"].get(
        consumer_name
    )

    if (
        existing_consumer is not None
        and existing_consumer != consumer
    ):
        raise ValueError(
            "Consumer already exists with different configuration"
        )

    contract["consumers"][consumer_name] = consumer

    # ----------------------------------------------
    # Consumer Group and membership
    # ----------------------------------------------

    group_action = data["group_action"]

    if group_action != "none":

        member = {
            "consumer_key": consumer_name
        }

        # ------------------------------------------
        # Create new Consumer Group
        # ------------------------------------------

        if group_action == "create":

            group_name = data["group_name"]

            group_config = {
                "name": group_name,
                "display_name": group_name,
                "labels": {},
                "managed_by": {},
                "policies": []
            }

            existing_group = contract["groups"].get(
                group_name
            )

            if (
                existing_group is not None
                and existing_group != group_config
            ):
                raise ValueError(
                    "Group already exists with different configuration"
                )

            contract["groups"][group_name] = group_config

            member["group_key"] = group_name

            membership_key = (
                consumer_name + "--" + group_name
            )

        # ------------------------------------------
        # Select existing Consumer Group
        # ------------------------------------------

        elif group_action == "existing":

            group_name = data["existing_group"]

            # Resolve name to actual Konnect UUID
            group_id = get_existing_group_id(
                gateway_id,
                group_name
            )

            member["existing_group_id"] = group_id

            membership_key = (
                consumer_name + "--" + group_id
            )

        # Save membership configuration
        contract["memberships"][
            membership_key
        ] = member

    # ----------------------------------------------
    # Save updated JSON
    # ----------------------------------------------

    contract_path.write_text(
        json.dumps(
            contract,
            indent=2,
            sort_keys=True
        ) + "\n",
        encoding="utf-8"
    )

    print(
        f"Successfully updated {environment} contract"
    )

    return environment


# --------------------------------------------------
# 6. GitHub Actions entry point
# --------------------------------------------------

if __name__ == "__main__":

    try:

        issue_body_file = Path(
            os.environ["ISSUE_BODY_FILE"]
        )

        environment = update(
            Path("."),
            issue_body_file.read_text(encoding="utf-8")
        )

        if "GITHUB_OUTPUT" in os.environ:

            with open(
                os.environ["GITHUB_OUTPUT"],
                "a",
                encoding="utf-8"
            ) as output:

                output.write(
                    f"environment={environment}\n"
                )

        print(
            "AI Gateway onboarding contract updated successfully"
        )

    except Exception as error:

        print(
            f"Onboarding failed: {error}",
            file=sys.stderr
        )

        sys.exit(1)
