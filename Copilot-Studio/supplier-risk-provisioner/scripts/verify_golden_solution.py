#!/usr/bin/env python3
"""Reject incomplete solution artifacts before a deployment can create an environment."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path


def fail(message: str) -> None:
    raise RuntimeError(message)


def resolve(project_root: Path, configured_path: str) -> Path:
    return (project_root / configured_path).resolve()


def archive_text(archive_path: Path) -> str:
    try:
        with zipfile.ZipFile(archive_path) as archive:
            names = archive.namelist()
            if "solution.xml" not in names:
                fail("Golden solution ZIP does not contain solution.xml.")
            chunks: list[str] = []
            for name in names:
                # Copilot Studio serializes tool and knowledge-source settings in
                # extensionless UTF-8 `data` files inside the solution package.
                # Read every non-binary archive entry so verification checks the
                # deployed SharePoint site URL, not only XML/JSON metadata.
                chunks.append(archive.read(name).decode("utf-8", errors="ignore"))
            return "\n".join(chunks)
    except zipfile.BadZipFile as error:
        raise RuntimeError("Golden solution artifact is not a valid ZIP file.") from error


def main() -> None:
    if len(sys.argv) != 2:
        raise RuntimeError("Usage: python verify_golden_solution.py <configuration-path>")

    config_path = Path(sys.argv[1]).resolve()
    project_root = config_path.parent.parent
    config = json.loads(config_path.read_text(encoding="utf-8"))
    solution = config.get("solution")
    if not isinstance(solution, dict):
        fail("Configuration has no solution section.")

    artifact_path = resolve(project_root, solution["artifactPath"])
    settings_path = resolve(project_root, solution["settingsPath"])
    contract_path = resolve(project_root, solution["contractPath"])
    missing = [str(path) for path in (artifact_path, settings_path, contract_path) if not path.is_file()]
    if missing:
        fail(
            "Complete golden solution is not available. Missing: "
            + ", ".join(missing)
            + ". Run .\\author-golden-solution.ps1 once to sign in and author/export the real connected solution; no environment was created."
        )

    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    archive_contents = archive_text(artifact_path)
    actual_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()

    if contract.get("schemaVersion") != 1:
        fail("Golden solution contract has an unsupported schemaVersion.")
    if contract.get("solutionUniqueName") != solution["uniqueName"]:
        fail("Golden solution contract does not match the configured solution unique name.")
    if contract.get("solutionZipSha256") != actual_hash:
        fail("Golden solution ZIP does not match its contract hash. Re-export and seal it before deployment.")

    expected_tables = {item["logicalName"] for item in config["data"]["tables"] if item.get("includeInGoldenSolution", True)}
    expected_relationships = {item["lookupName"] for item in config["data"]["relationships"]}
    expected_workflows = {item["id"] for item in config["workflows"]}
    expected_workflow_names = {item["displayName"] for item in config["workflows"]}
    configured_agents = [config["agent"], *config.get("additionalAgents", [])]
    components = contract.get("components", {})
    if set(components.get("tables", [])) != expected_tables:
        fail("Golden solution contract does not contain exactly the configured Dataverse tables.")
    if set(components.get("relationships", [])) != expected_relationships:
        fail("Golden solution contract does not contain exactly the configured Dataverse relationships.")
    workflow_proof = components.get("workflows", [])
    if {item.get("id") for item in workflow_proof} != expected_workflows:
        fail("Golden solution contract does not contain exactly the two configured workflow IDs.")
    if {item.get("displayName") for item in workflow_proof} != expected_workflow_names:
        fail("Golden solution contract does not contain exactly the two configured workflow names.")
    workflow_ids = {item.get("workflowId") for item in workflow_proof}
    if len(workflow_ids) != 2 or not all(isinstance(value, str) and value for value in workflow_ids):
        fail("Golden solution contract does not record both live workflow identities.")
    workflow_ids_by_config_id = {item.get("id"): item.get("workflowId") for item in workflow_proof}
    agents_by_id = {item.get("id"): item for item in components.get("agents", [])}
    if set(agents_by_id) != {item["id"] for item in configured_agents}:
        fail("Golden solution contract does not prove exactly the configured agents.")
    for configured_agent in configured_agents:
        agent = agents_by_id[configured_agent["id"]]
        expected_tools = set(configured_agent.get("tools", []))
        if agent.get("displayName") != configured_agent["displayName"] or not agent.get("agentId") or set(agent.get("tools", [])) != expected_tools:
            fail(f"Golden solution contract does not prove the configured shape of {configured_agent['displayName']}.")
        expected_agent_workflow_ids = {workflow_ids_by_config_id[tool_id] for tool_id in expected_tools if tool_id in workflow_ids_by_config_id}
        if len(expected_agent_workflow_ids) != len(expected_tools) or set(agent.get("workflowIds", [])) != expected_agent_workflow_ids:
            fail(f"Golden solution contract does not prove the workflow bindings for {configured_agent['displayName']}.")
        expected_knowledge = [
            {"name": item["id"], "displayName": item["displayName"], "description": item["description"], "kind": item["kind"], "siteUrl": item["siteUrl"]}
            for item in configured_agent.get("knowledgeSources", [])
        ]
        if agent.get("knowledgeSources", []) != expected_knowledge:
            fail(f"Golden solution contract does not prove the knowledge configuration for {configured_agent['displayName']}.")

    connection_references = settings.get("ConnectionReferences")
    if not isinstance(connection_references, list) or not connection_references:
        fail("Golden solution settings have no connection reference for the Dataverse workflows.")
    contract_references = set(components.get("connectionReferences", []))
    settings_references = {item.get("LogicalName") for item in connection_references if item.get("LogicalName")}
    if not contract_references or not contract_references.issubset(settings_references):
        fail("Golden solution contract and settings do not agree on connection references.")

    # This checks the exported solution itself, rather than trusting the sidecar contract alone.
    archive_identifiers = expected_tables | expected_relationships | workflow_ids | expected_workflow_names
    for configured_agent in configured_agents:
        archive_identifiers.add(configured_agent["displayName"])
        archive_identifiers.update(source["siteUrl"] for source in configured_agent.get("knowledgeSources", []))
    for identifier in archive_identifiers:
        if identifier.lower() not in archive_contents.lower():
            fail(f"Golden solution ZIP does not contain required component identifier '{identifier}'.")

    print(json.dumps({
        "artifactPath": str(artifact_path),
        "settingsPath": str(settings_path),
        "contractPath": str(contract_path),
        "solutionUniqueName": solution["uniqueName"],
        "connectionReferences": sorted(settings_references),
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
