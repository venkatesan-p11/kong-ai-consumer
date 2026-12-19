import json
import os
import re
import uuid
import urllib.request
import urllib.parse

from pathlib import Path


ENVIRONMENTS = [
    "dev",
    "qa",
    "preprod",
    "prod"
]


FIELDS = {
    "Environment": "environment",
    "Consumer name": "consumer_name",
    "Consumer display name": "consumer_display_name",
    "Consumer type": "consumer_type",
    "OAuth custom ID": "custom_id",
    "Group action": "group_action",
    "Group name (for create)": "group_name",
    "Existing Consumer Group": "existing_group",
}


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


def get_existing_group_id(gateway_id, group_name):

    token = os.environ["KONNECT_TOKEN"]

    base_url = os.environ[
        "KONNECT_SERVER_URL"
    ].rstrip("/")

    url = (
        f"{base_url}/v1/ai-gateways/"
        f"{gateway_id}/consumer-groups"
    )

    matches = []
    visited = set()

    while url:

        if url in visited:
            raise ValueError("Pagination loop detected")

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

        for group in data.get("data", []):

            if group.get("name") == group_name:
                matches.append(group)

        next_url = (
            data.get("next")
            or (data.get("links") or {}).get("next")
        )

        url = (
            urllib.parse.urljoin(base_url + "/", next_url)
            if next_url
            else None
        )

        if url and (
            urllib.parse.urlparse(url).netloc
            != urllib.parse.urlparse(base_url).netloc
        ):
            raise ValueError("Unexpected pagination host")

    if len(matches) == 0:
        raise ValueError(
            f"Consumer Group '{group_name}' not found in Konnect"
        )

    if len(matches) > 1:
        raise ValueError(
            f"Multiple Consumer Groups named '{group_name}' found"
        )

    group_id = matches[0]["id"]

    uuid.UUID(group_id)

    return group_id


def update(root, body):

    data = parse(body)

    environment = data["environment"]

    if environment not in ENVIRONMENTS:
        raise ValueError("Invalid environment")

    if data["consumer_type"] not in ["oauth", "api-key"]:
        raise ValueError("Invalid Consumer type")

    if data["group_action"] not in [
        "none",
        "create",
        "existing"
    ]:
        raise ValueError("Invalid Group action")

    consumer_name = data["consumer_name"]

    if not consumer_name:
        raise ValueError("Consumer name required")

    if not data["consumer_display_name"]:
        raise ValueError("Consumer display name required")

    contract_path = (
        root
        / "environments"
        / environment
        / "onboarding.json"
    )

    contract = json.loads(
        contract_path.read_text()
    )

    gateway_id = contract["gateway_id"]

    uuid.UUID(gateway_id)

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

    action = data["group_action"]

    if action != "none":

        membership = {
            "consumer_key": consumer_name
        }

        if action == "create":

            group_name = data["group_name"]

            if not group_name:
                raise ValueError("Group name required")

            group_config = {
                "name": group_name,
                "display_name": group_name,
                "labels": {},
                "managed_by": {},
                "policies": []
            }

            existing_config = contract["groups"].get(
                group_name
            )

            if (
                existing_config is not None
                and existing_config != group_config
            ):
                raise ValueError(
                    "Group already has different configuration"
                )

            contract["groups"][group_name] = group_config

            membership["group_key"] = group_name

            membership_key = (
                consumer_name + "--" + group_name
            )

        elif action == "existing":

            group_name = data["existing_group"]

            if not group_name or group_name == "None":
                raise ValueError(
                    "Select an existing Consumer Group"
                )

            group_id = get_existing_group_id(
                gateway_id,
                group_name
            )

            membership["existing_group_id"] = group_id

            membership_key = (
                consumer_name + "--" + group_id
            )

        contract["memberships"][
            membership_key
        ] = membership

    contract_path.write_text(
        json.dumps(
            contract,
            indent=2,
            sort_keys=True
        ) + "\n"
    )

    return environment


if __name__ == "__main__":

    environment = update(
        Path("."),
        Path(
            os.environ["ISSUE_BODY_FILE"]
        ).read_text()
    )

    if "GITHUB_OUTPUT" in os.environ:

        with open(
            os.environ["GITHUB_OUTPUT"],
            "a"
        ) as output:

            output.write(
                f"environment={environment}\n"
            )

    print(
        f"Updated {environment} onboarding contract"
    )
