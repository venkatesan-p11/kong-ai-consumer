#!/usr/bin/env python3
"""Synchronize Konnect AI Consumer Group names into a GitHub Issue Form.

Run from the repository root. Requires PyYAML and environment variables
KONNECT_TOKEN and KONNECT_SERVER_URL. This script only updates the form;
existing-group name -> UUID resolution is handled by the onboarding script.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

ENVIRONMENTS = ("dev", "qa", "preprod", "prod")
FORM = Path(".github/ISSUE_TEMPLATE/ai-onboarding.yml")


def get_groups(base_url, token, gateway_id):
    url = f"{base_url}/v1/ai-gateways/{urllib.parse.quote(gateway_id, safe='')}/consumer-groups"
    groups = []
    seen_urls = set()
    while url:
        if url in seen_urls:
            raise RuntimeError("Konnect pagination loop detected")
        seen_urls.add(url)
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        })
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.load(response)
        if not isinstance(payload.get("data"), list):
            raise ValueError("Unexpected Konnect API response: missing data list")
        groups.extend(payload["data"])
        # Only follow explicit pagination links. Do not silently assume more pages.
        next_link = payload.get("next") or (payload.get("links") or {}).get("next")
        if next_link and not isinstance(next_link, str):
            raise ValueError("Unexpected pagination link")
        url = urllib.parse.urljoin(base_url + "/", next_link) if next_link else None
        if url and urllib.parse.urlparse(url).netloc != urllib.parse.urlparse(base_url).netloc:
            raise ValueError("Refusing pagination URL outside Konnect API host")
    return groups


def main():
    token = os.environ.get("KONNECT_TOKEN", "").strip()
    base_url = os.environ.get("KONNECT_SERVER_URL", "").rstrip("/")
    if not token or not base_url.startswith("https://"):
        raise ValueError("Set KONNECT_TOKEN and an HTTPS KONNECT_SERVER_URL")

    # The dropdown is global, so names are deduplicated across environments.
    # The onboarding script MUST resolve the name against the selected gateway.
    names = set()
    configured = 0
    for env in ENVIRONMENTS:
        contract_path = Path("environments") / env / "onboarding.json"
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        gateway_id = str(contract.get("gateway_id", ""))
        if not gateway_id or gateway_id.startswith("REPLACE_WITH_"):
            print(f"Skipping {env}: gateway ID not configured")
            continue
        configured += 1
        groups = get_groups(base_url, token, gateway_id)
        for group in groups:
            name = group.get("name")
            if isinstance(name, str) and name.strip() and name != "None":
                names.add(name.strip())
        print(f"{env}: retrieved {len(groups)} groups")

    if configured == 0:
        raise ValueError("No environment gateway IDs configured")

    form = yaml.safe_load(FORM.read_text(encoding="utf-8"))
    matches = [item for item in form.get("body", []) if item.get("id") == "existing_group"]
    if len(matches) != 1 or matches[0].get("type") != "dropdown":
        raise ValueError("Issue Form needs exactly one dropdown with id existing_group")
    matches[0].setdefault("attributes", {})["options"] = ["None"] + sorted(names, key=str.casefold)
    updated = yaml.safe_dump(form, sort_keys=False, allow_unicode=True)
    if FORM.read_text(encoding="utf-8") != updated:
        FORM.write_text(updated, encoding="utf-8")
        print(f"Updated Issue Form with {len(names)} distinct group names")
    else:
        print("Issue Form already up to date")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, urllib.error.URLError) as exc:
        print(f"Group sync failed: {exc}", file=sys.stderr)
        sys.exit(1)
