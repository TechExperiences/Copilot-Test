#!/usr/bin/env python3
"""Create the two unpublished, independently configured golden agents."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from copilot_mcp_call import McpClient


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.strip()
        if not value or value.startswith("#") or "=" not in value:
            continue
        key, item = value.split("=", 1)
        os.environ[key] = item.strip().strip('"').strip("'")


def payload(result: dict) -> dict:
    content = result.get("content", [])
    if not content or content[0].get("type") != "text":
        raise RuntimeError("Copilot Studio MCP returned no readable response.")
    return json.loads(content[0]["text"])


def call(client: McpClient, tool: str, arguments: dict) -> dict:
    return payload(client.request("tools/call", {"name": tool, "arguments": arguments}))


def configured_agents(configuration: dict) -> list[dict]:
    return [configuration["agent"], *configuration.get("additionalAgents", [])]


def configured_knowledge(agent: dict) -> list[dict]:
    return [
        {
            "name": source["id"],
            "displayName": source["displayName"],
            "description": source["description"],
            "kind": source["kind"],
            "siteUrl": source["siteUrl"],
        }
        for source in agent.get("knowledgeSources", [])
    ]


def knowledge_signature(items: list[dict]) -> list[tuple]:
    return sorted((item.get("displayName"), item.get("description"), item.get("kind"), item.get("siteUrl")) for item in items)


def publish_if_required(client: McpClient, agent: dict, agent_id: str) -> str:
    """Publish once and wait for a terminal server-confirmed state."""
    if not agent.get("publish", False):
        return "NotPublished"
    requested = call(client, "manage_agents", {"action": "publish", "parameters": {"agentId": agent_id}, "responseMode": "inline"})
    if requested.get("status") not in {"succeeded", "accepted", "running"}:
        raise RuntimeError(f"Publishing {agent['displayName']} was rejected: " + json.dumps(requested))
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        status = call(client, "manage_agents", {"action": "get_publish_status", "parameters": {"agentId": agent_id}, "responseMode": "inline"})
        data = status.get("data", {})
        state = data.get("state")
        if state == "Finished":
            return state
        if state in {"Failed", "NotPublished"} or status.get("status") in {"failed", "partial"}:
            raise RuntimeError(f"Publishing {agent['displayName']} did not complete: " + json.dumps(status))
        time.sleep(5)
    raise RuntimeError(f"Publishing {agent['displayName']} did not finish within five minutes.")


def output_record(agent: dict, data: dict, tool_ids: list[str], knowledge_sources: list[dict], publish_state: str) -> dict:
    return {
        "id": agent["id"], "agentId": data["agentId"], "displayName": data.get("displayName"),
        "revision": data.get("revision"), "editUrl": data.get("editUrl"), "persisted": True,
        "saveMode": "draft", "publishState": publish_state, "tools": tool_ids, "knowledgeSources": knowledge_sources,
    }


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env")
    configuration = json.loads((project_root / "config" / "supplier-risk.production.json").read_text(encoding="utf-8"))
    expected_environment = os.environ.get("SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID")
    workflow_file = project_root / "out" / "golden-workflows.json"
    if not expected_environment or not workflow_file.is_file():
        raise RuntimeError("Create and publish the golden workflows before creating the agent.")
    workflows = json.loads(workflow_file.read_text(encoding="utf-8"))["workflows"]
    workflow_ids = {item["displayName"]: item["workflowId"] for item in workflows}
    agents = configured_agents(configuration)
    workflow_name_by_config_id = {item["id"]: item["displayName"] for item in configuration["workflows"]}
    for agent in agents:
        unknown_tools = set(agent.get("tools", [])) - set(workflow_name_by_config_id)
        if unknown_tools:
            raise RuntimeError(f"{agent['displayName']} declares unknown workflow tool IDs: {sorted(unknown_tools)}")
        missing_workflows = [workflow_name_by_config_id[tool] for tool in agent.get("tools", []) if workflow_name_by_config_id[tool] not in workflow_ids]
        if missing_workflows:
            raise RuntimeError(f"golden-workflows.json lacks workflows required by {agent['displayName']}: {missing_workflows}")

    client = McpClient()
    try:
        client.request("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "supplier-risk-provisioner", "version": "0.1.0"}})
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        callable_result = call(client, "discover_resources", {"action": "callable_workflows", "parameters": {}, "responseMode": "inline"})
        callable_ids = {item.get("workflowId") for item in callable_result.get("data", {}).get("items", [])}

        inventory = call(client, "manage_agents", {"action": "list", "parameters": {}, "responseMode": "inline"})
        existing_by_name = {item.get("displayName"): item for item in inventory.get("data", {}).get("items", [])}

        results: list[dict] = []
        for agent in agents:
            tools = []
            for tool_id in agent.get("tools", []):
                workflow_name = workflow_name_by_config_id[tool_id]
                workflow_id = workflow_ids[workflow_name]
                if workflow_id not in callable_ids:
                    raise RuntimeError(f"{workflow_name} must be activated and callable before binding it to {agent['displayName']}.")
                tools.append({
                    "name": tool_id.replace("-", "_"),
                    "displayName": workflow_name,
                    "description": "Use for the configured workflow capability.",
                    "kind": "WorkflowTool",
                    "workflowId": workflow_id,
                })
            instructions_path = project_root / agent["instructionsFile"]
            knowledge_sources = configured_knowledge(agent)
            definition = {
                "displayName": agent["displayName"],
                "instructions": instructions_path.read_text(encoding="utf-8"),
                "model": {"series": "Auto"},
                "tools": tools,
                "knowledgeSources": knowledge_sources,
                "enableWebSearch": False,
                "enableMemory": False,
            }
            existing = existing_by_name.get(agent["displayName"])
            if existing:
                inspected = call(client, "manage_agents", {"action": "get_definition", "parameters": {"agentId": existing["agentId"]}, "responseMode": "inline"})
                data = inspected.get("data", {})
                actual = data.get("definition", {})
                actual_tool_ids = [item.get("workflowId") for item in actual.get("tools", [])]
                if (
                    actual.get("instructions") != definition["instructions"]
                    or set(actual_tool_ids) != {tool["workflowId"] for tool in tools}
                    or knowledge_signature(actual.get("knowledgeSources", [])) != knowledge_signature(knowledge_sources)
                    or actual.get("enableWebSearch") is not False
                    or actual.get("enableMemory") is not False
                ):
                    raise RuntimeError(f"Existing {agent['displayName']} does not match configuration; refusing to overwrite it.")
                publish_state = publish_if_required(client, agent, data["agentId"])
                results.append(output_record(agent, data, actual_tool_ids, knowledge_sources, publish_state))
                continue

            validation = call(client, "manage_agents", {"action": "validate", "parameters": {"definition": definition}, "responseMode": "inline"})
            if validation.get("status") != "succeeded" or not validation.get("data", {}).get("valid", False):
                raise RuntimeError(f"{agent['displayName']} validation failed: " + json.dumps(validation))
            created = call(client, "manage_agents", {"action": "create", "parameters": {"definition": definition}, "responseMode": "inline"})
            data = created.get("data", {})
            if created.get("status") != "succeeded" or not data.get("persisted") or not data.get("agentId"):
                raise RuntimeError(f"{agent['displayName']} creation outcome is not confirmed: " + json.dumps(created))
            publish_state = publish_if_required(client, agent, data["agentId"])
            results.append(output_record(agent, data, [tool["workflowId"] for tool in tools], knowledge_sources, publish_state))
        output = {"environmentId": expected_environment, "agents": results}
        (project_root / "out" / "golden-agents.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(output, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
