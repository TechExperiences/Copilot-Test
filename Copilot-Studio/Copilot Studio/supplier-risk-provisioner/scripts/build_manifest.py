#!/usr/bin/env python3
"""Build the Supplier Risk deployment manifest from approved CSV data."""

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


def fail(message: str) -> None:
    raise RuntimeError(message)


def schema_name(logical_name: str, column: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", " ", column).strip()
    pascal = "".join(part[:1].upper() + part[1:] for part in cleaned.split())
    return f"{logical_name.split('_')[0]}_{pascal}"


def infer_type(values: list[str], column: str) -> str:
    non_empty = [value for value in values if value != ""]
    if not non_empty:
        return "Text"
    if all(re.fullmatch(r"(?i:yes|no|true|false)", value) for value in non_empty):
        return "Boolean"
    if all(re.fullmatch(r"-?\d+", value) for value in non_empty):
        return "WholeNumber"
    if re.search(r"date$", column, re.IGNORECASE) and all(
        re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) for value in non_empty
    ):
        return "DateOnly"
    return "Text"


def load_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        return reader.fieldnames or [], list(reader)


def preserved_schema_name(column: str) -> str:
    prefix, separator, remainder = column.partition("_")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", column):
        fail(f"A preserved Dataverse column name must be a valid logical name: {column}")
    # Dataverse system-managed fields such as statecode have no publisher
    # prefix. They are recorded in the manifest but never sent as attributes.
    if not separator:
        return column
    cleaned = re.sub(r"[^A-Za-z0-9]+", " ", remainder).strip()
    return f"{prefix}_{''.join(part[:1].upper() + part[1:] for part in cleaned.split())}"


def validate_relationships(tables: list[dict], relationships: list[dict]) -> None:
    tables_by_name = {table["logicalName"]: table for table in tables}
    relationship_schemas: set[str] = set()
    source_lookups: set[str] = set()
    for relationship in relationships:
        source = tables_by_name.get(relationship["fromTable"])
        target = tables_by_name.get(relationship["toTable"])
        if source is None or target is None:
            fail(f"Relationship references an unknown table: {relationship}")
        source_columns = {column["sourceName"] for column in source["columns"]}
        target_columns = {column["sourceName"] for column in target["columns"]}
        if relationship["fromColumn"] not in source_columns:
            fail(f"Relationship source column is missing: {relationship['fromTable']}.{relationship['fromColumn']}")
        if relationship["toColumn"] not in target_columns:
            fail(f"Relationship target column is missing: {relationship['toTable']}.{relationship['toColumn']}")
        schema_name = f"{relationship['fromTable']}_{relationship['lookupName']}"
        source_lookup = f"{relationship['fromTable']}:{relationship['lookupName']}"
        if schema_name in relationship_schemas or source_lookup in source_lookups:
            fail(f"Duplicate relationship lookup/schema name: {schema_name}")
        if len(schema_name) > 128 or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", schema_name):
            fail(f"Invalid Dataverse relationship schema name: {schema_name}")
        relationship_schemas.add(schema_name)
        source_lookups.add(source_lookup)


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python build_manifest.py <config-path>")

    config_path = Path(sys.argv[1]).resolve()
    project_root = config_path.parent.parent
    config = json.loads(config_path.read_text(encoding="utf-8"))
    data_folder = (project_root / config["data"]["folder"]).resolve()
    configured_agents = [config["agent"], *config.get("additionalAgents", [])]
    agent_ids: set[str] = set()
    agents: list[dict] = []
    for agent_config in configured_agents:
        agent_id = agent_config.get("id")
        if not agent_id or agent_id in agent_ids:
            fail("Each configured agent must have a unique non-empty id.")
        agent_ids.add(agent_id)
        instructions_path = (project_root / agent_config["instructionsFile"]).resolve()
        if not instructions_path.exists():
            fail(f"Missing agent instructions file: {instructions_path}")
        instructions = instructions_path.read_text(encoding="utf-8").strip()
        if not instructions:
            fail(f"Agent instructions must not be empty: {agent_config['displayName']}")
        agents.append({
            **agent_config,
            "instructionsPath": str(instructions_path),
            "instructions": instructions,
            "hasPlaceholderInstructions": bool(re.search(r"Pending business instructions", instructions, re.IGNORECASE)),
        })

    tables: list[dict] = []
    for table_config in config["data"]["tables"]:
        source_file = data_folder / table_config["file"]
        if not source_file.exists():
            fail(f"Missing configured data file: {source_file}")
        headers, source_rows = load_csv(source_file)
        if not headers:
            fail(f"Configured data file has no column headers: {source_file}")
        if not source_rows and not table_config.get("schemaOnly", False):
            fail(f"Configured data file has no records: {source_file}")
        if not table_config.get("schemaOnly", False) and not table_config.get("primaryKeyColumn"):
            fail(f"Configured data table requires a primaryKeyColumn: {source_file}")
        system_managed_columns = set(table_config.get("systemManagedColumns", []))
        configured_types = table_config.get("columnTypes", {})
        columns = []
        for name in headers:
            values = [row.get(name, "") or "" for row in source_rows]
            preserved = table_config.get("preserveColumnLogicalNames", False)
            columns.append(
                {
                    "sourceName": name,
                    "schemaName": preserved_schema_name(name) if preserved else schema_name(table_config["logicalName"], name),
                    "logicalName": name if preserved else f"{table_config['logicalName'].split('_')[0]}_{re.sub(r'[^a-z0-9]+', '', name.lower())}",
                    "type": configured_types.get(name, infer_type(values, name)),
                    "maxLength": max(100, *(len(value) for value in values)),
                    "systemManaged": name in system_managed_columns,
                }
            )
        tables.append({
            **table_config,
            "rowCount": 0 if table_config.get("schemaOnly", False) else len(source_rows),
            "columns": columns,
            "rows": [] if table_config.get("schemaOnly", False) else source_rows,
        })

    validate_relationships(tables, config["data"]["relationships"])

    workflows = []
    for workflow in config["workflows"]:
        specification_path = (project_root / workflow["specificationFile"]).resolve()
        if not specification_path.exists():
            fail(f"Missing workflow specification file: {specification_path}")
        specification = json.loads(specification_path.read_text(encoding="utf-8"))
        if specification["id"] != workflow["id"]:
            fail(f"Workflow ID mismatch in {specification_path}")
        workflows.append({**workflow, "specificationPath": str(specification_path), "specification": specification})

    manifest = {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "project": config["project"],
        "environmentPolicy": {
            "createFreshForEveryRun": not config["project"]["environment"]["reuseExisting"],
            "publishAgents": {agent["id"]: agent["publish"] for agent in configured_agents},
        },
        "tables": tables,
        "relationships": config["data"]["relationships"],
        "agent": agents[0],
        "agents": agents,
        "workflows": workflows,
    }
    output_directory = project_root / "out"
    output_directory.mkdir(parents=True, exist_ok=True)
    output_path = output_directory / "deployment-manifest.json"
    output_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Manifest created: {output_path}")
    print(f"Tables: {len(tables)}; rows: {sum(table['rowCount'] for table in tables)}; relationships: {len(manifest['relationships'])}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
