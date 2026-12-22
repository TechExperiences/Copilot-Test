#!/usr/bin/env python3
"""Verify the independent schema prerequisite package before deployment."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 2:
        raise RuntimeError("Usage: python verify_schema_solution.py <config-path>")
    config_path = Path(sys.argv[1]).resolve()
    root = config_path.parent.parent
    config = json.loads(config_path.read_text(encoding="utf-8"))
    solution = config["solution"]
    artifact = (root / solution["schemaArtifactPath"]).resolve()
    contract_path = (root / solution["schemaContractPath"]).resolve()
    if not artifact.is_file() or not contract_path.is_file():
        raise RuntimeError("The schema prerequisite solution is missing. Rebuild and export it before deployment; no target environment was created.")
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    if contract.get("schemaUniqueName") != solution["schemaUniqueName"]:
        raise RuntimeError("Schema package contract does not match the configured schema solution.")
    if contract.get("sha256") != hashlib.sha256(artifact.read_bytes()).hexdigest():
        raise RuntimeError("Schema package does not match its integrity contract.")
    expected = {table["logicalName"] for table in config["data"]["tables"] if table.get("includeInSchemaPrerequisite", True)}
    if set(contract.get("tables", [])) != expected:
        raise RuntimeError("Schema package contract does not contain exactly the configured tables.")
    with zipfile.ZipFile(artifact) as archive:
        content = "\n".join(archive.read(name).decode("utf-8", errors="ignore") for name in archive.namelist())
    for identifier in expected:
        if identifier.lower() not in content.lower():
            raise RuntimeError(f"Schema package does not contain required table '{identifier}'.")
    expected_relationships = [
        f"{relationship['fromTable']}_{relationship['lookupName']}"
        for relationship in config["data"]["relationships"]
    ]
    if contract.get("relationships") != expected_relationships:
        raise RuntimeError("Schema package contract does not contain exactly the configured relationships.")
    for identifier in expected_relationships:
        if identifier.lower() not in content.lower():
            raise RuntimeError(f"Schema package does not contain required relationship '{identifier}'.")
    print(json.dumps({"artifactPath": str(artifact), "schemaUniqueName": solution["schemaUniqueName"]}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
