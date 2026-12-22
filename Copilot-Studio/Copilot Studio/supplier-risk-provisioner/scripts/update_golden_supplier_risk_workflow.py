#!/usr/bin/env python3
"""Apply an approved canvas-shaped workflow update to the golden environment."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from author_golden_workflows import procurement_workflow, supplier_risk_workflow
from copilot_mcp_call import McpClient


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.strip()
        if value and not value.startswith("#") and "=" in value:
            key, item = value.split("=", 1)
            os.environ[key] = item.strip().strip('"').strip("'")


def payload(result: dict) -> dict:
    content = result.get("content", [])
    if not content or content[0].get("type") != "text":
        raise RuntimeError("Copilot Studio MCP returned no readable response.")
    return json.loads(content[0]["text"])


def call(client: McpClient, tool: str, arguments: dict) -> dict:
    return payload(client.request("tools/call", {"name": tool, "arguments": arguments}))


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    load_dotenv(root / ".env")
    choices = {
        "Get Supplier Risk Context": supplier_risk_workflow,
        "Dataverse Procurement Data": procurement_workflow,
    }
    display_name = sys.argv[1] if len(sys.argv) == 2 else "Get Supplier Risk Context"
    if display_name not in choices:
        raise RuntimeError("Use exactly one workflow display name: " + ", ".join(choices))
    golden = json.loads((root / "out" / "golden-workflows.json").read_text(encoding="utf-8"))
    item = next((value for value in golden["workflows"] if value["displayName"] == display_name), None)
    if not item:
        raise RuntimeError(f"golden-workflows.json does not identify {display_name}.")

    client = McpClient()
    try:
        client.request("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "supplier-risk-provisioner", "version": "0.1.0"}})
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        current = call(client, "manage_workflows", {"action": "get_definition", "parameters": {"workflowId": item["workflowId"]}, "responseMode": "inline"})
        data = current.get("data", {})
        connections = data.get("connections", {})
        if not connections:
            raise RuntimeError("The existing workflow has no verified Dataverse connection bindings.")
        connection_key = next(iter(connections))
        desired = choices[display_name](connection_key, connections)
        validation = call(client, "manage_workflows", {"action": "validate", "parameters": desired, "responseMode": "inline"})
        if validation.get("status") != "succeeded" or not validation.get("data", {}).get("valid", False):
            raise RuntimeError("The approved workflow definition did not validate: " + json.dumps(validation))
        updated = call(client, "manage_workflows", {
            "action": "update",
            "parameters": {
                "workflowId": item["workflowId"], "expectedRevision": data["revision"],
                "displayName": display_name, "connections": connections,
                "definition": desired["definition"],
            },
            "responseMode": "inline",
        })
        update_data = updated.get("data", {})
        if updated.get("status") != "succeeded" or not update_data.get("persisted"):
            raise RuntimeError("Workflow update did not persist: " + json.dumps(updated))
        published = call(client, "manage_workflows", {"action": "publish", "parameters": {"workflowId": item["workflowId"]}, "responseMode": "inline"})
        if published.get("status") not in {"succeeded", "accepted", "running"}:
            raise RuntimeError("Workflow publication was rejected: " + json.dumps(published))
        summary = call(client, "manage_workflows", {"action": "get_summary", "parameters": {"workflowId": item["workflowId"]}, "responseMode": "inline"})
        lifecycle = summary.get("data", {}).get("summary", {}).get("state")
        if lifecycle != "Activated":
            raise RuntimeError("Workflow save succeeded but activation was not confirmed: " + json.dumps(summary))
        item.update({"revision": update_data.get("revision"), "editUrl": update_data.get("editUrl")})
        (root / "out" / "golden-workflows.json").write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"workflowId": item["workflowId"], "saved": True, "published": published.get("status"), "state": lifecycle}, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
