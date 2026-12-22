#!/usr/bin/env python3
"""Write the deployment contract after a real connected golden solution has been exported."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 2:
        raise RuntimeError("Usage: python seal_golden_solution.py <configuration-path>")
    config_path = Path(sys.argv[1]).resolve()
    project_root = config_path.parent.parent
    config = json.loads(config_path.read_text(encoding="utf-8"))
    solution = config["solution"]
    artifact = (project_root / solution["artifactPath"]).resolve()
    settings = (project_root / solution["settingsPath"]).resolve()
    contract = (project_root / solution["contractPath"]).resolve()
    if not artifact.is_file() or not settings.is_file():
        raise RuntimeError("Export the complete golden solution and create its PAC deployment-settings file before sealing it.")

    settings_data = json.loads(settings.read_text(encoding="utf-8"))
    references = [item.get("LogicalName") for item in settings_data.get("ConnectionReferences", []) if item.get("LogicalName")]
    if not references:
        raise RuntimeError("The exported solution has no connection references. Do not seal an agent whose workflows are not connected to Dataverse.")

    workflow_proof_path = project_root / "out" / "golden-workflows.json"
    agent_proof_path = project_root / "out" / "golden-agents.json"
    if not workflow_proof_path.is_file() or not agent_proof_path.is_file():
        raise RuntimeError("The recorded golden workflow and agent identities are missing. Author the real connected components before sealing the solution.")
    workflow_proof = json.loads(workflow_proof_path.read_text(encoding="utf-8"))
    agents_proof = json.loads(agent_proof_path.read_text(encoding="utf-8"))
    workflows_by_name = {
        item.get("displayName"): item.get("workflowId")
        for item in workflow_proof.get("workflows", [])
        if item.get("displayName") and item.get("workflowId")
    }
    configured_workflows = [
        {
            "id": item["id"],
            "displayName": item["displayName"],
            "workflowId": workflows_by_name.get(item["displayName"]),
        }
        for item in config["workflows"]
    ]
    if any(not item["workflowId"] for item in configured_workflows):
        raise RuntimeError("The golden workflow proof does not identify both configured workflows.")
    workflow_ids_by_config_id = {item["id"]: item["workflowId"] for item in configured_workflows}
    configured_agents = [config["agent"], *config.get("additionalAgents", [])]
    proof_by_id = {item.get("id"): item for item in agents_proof.get("agents", [])}
    if set(proof_by_id) != {item["id"] for item in configured_agents}:
        raise RuntimeError("The golden agent proof does not identify exactly the configured agents.")
    sealed_agents = []
    for configured_agent in configured_agents:
        agent_proof = proof_by_id[configured_agent["id"]]
        expected_agent_workflow_ids = {
            workflow_ids_by_config_id[tool_id]
            for tool_id in configured_agent.get("tools", [])
            if tool_id in workflow_ids_by_config_id
        }
        if len(expected_agent_workflow_ids) != len(configured_agent.get("tools", [])):
            raise RuntimeError(f"The configured tool list for {configured_agent['displayName']} contains an unknown workflow.")
        if set(agent_proof.get("tools", [])) != expected_agent_workflow_ids:
            raise RuntimeError(f"The golden agent proof does not bind exactly the configured tools for {configured_agent['displayName']}.")
        configured_knowledge = [
            {"name": item["id"], "displayName": item["displayName"], "description": item["description"], "kind": item["kind"], "siteUrl": item["siteUrl"]}
            for item in configured_agent.get("knowledgeSources", [])
        ]
        if agent_proof.get("knowledgeSources", []) != configured_knowledge:
            raise RuntimeError(f"The golden agent proof does not contain exactly the configured knowledge sources for {configured_agent['displayName']}.")
        sealed_agents.append({
            "id": configured_agent["id"], "agentId": agent_proof["agentId"], "displayName": agent_proof["displayName"],
            "tools": configured_agent.get("tools", []), "workflowIds": agent_proof["tools"],
            "knowledgeSources": configured_knowledge,
        })

    sealed = {
        "schemaVersion": 1,
        "solutionUniqueName": solution["uniqueName"],
        "solutionZipSha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        "components": {
            "tables": [item["logicalName"] for item in config["data"]["tables"] if item.get("includeInGoldenSolution", True)],
            "relationships": [item["lookupName"] for item in config["data"]["relationships"]],
            "workflows": configured_workflows,
            "connectionReferences": references,
            "agents": sealed_agents,
        },
    }
    contract.write_text(json.dumps(sealed, indent=2) + "\n", encoding="utf-8")
    print(f"Golden solution contract written: {contract}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
