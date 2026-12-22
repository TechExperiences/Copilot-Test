#!/usr/bin/env python3
"""Create the approved golden-environment Dataverse connection in one MCP session."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from copilot_mcp_call import McpClient


CONNECTOR_ID = "shared_commondataserviceforapps"


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        os.environ[name] = value.strip().strip('"').strip("'")


def payload(result: dict) -> dict:
    content = result.get("content", [])
    if not content or content[0].get("type") != "text":
        raise RuntimeError("Copilot Studio MCP returned no readable connection-plan payload.")
    return json.loads(content[0]["text"])


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env")
    expected_environment = os.environ.get("SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID")
    expected_upn = os.environ.get("SUPPLIER_RISK_ENVIRONMENT_ADMIN_UPN")
    if not expected_environment or not expected_upn:
        raise RuntimeError("The golden environment ID and administrator UPN must be set in .env.")

    client = McpClient()
    try:
        client.request("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "supplier-risk-provisioner", "version": "0.1.0"},
        })
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        status = payload(client.request("tools/call", {"name": "copilot_studio_status", "arguments": {}}))
        if not status.get("signedIn"):
            raise RuntimeError("Copilot Studio MCP is not signed in. Run author-golden-solution.ps1 first.")

        plan = payload(client.request("tools/call", {
            "name": "copilot_studio_prepare_connection",
            "arguments": {"connector": CONNECTOR_ID, "createNew": True, "useSingleSignOn": True},
        }))
        expected = {
            "state": "confirmation_required",
            "connector": CONNECTOR_ID,
            "environmentId": expected_environment,
            "signedInAccount": expected_upn,
            "action": "create",
        }
        mismatches = {key: {"expected": value, "actual": plan.get(key)} for key, value in expected.items() if plan.get(key) != value}
        if mismatches:
            raise RuntimeError("The prepared connection plan does not match the approved scope: " + json.dumps(mismatches))
        if plan.get("ring") != "prod" or not plan.get("planId"):
            raise RuntimeError("The prepared connection plan is incomplete or targets an unexpected service ring.")

        applied = client.request("tools/call", {
            "name": "copilot_studio_setup_connection",
            "arguments": {"planId": plan["planId"], "confirm": True},
        })
        print(json.dumps({"preparedPlan": plan, "result": applied}, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
