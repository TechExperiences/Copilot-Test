#!/usr/bin/env python3
"""Write an integrity contract for the schema prerequisite solution."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 2:
        raise RuntimeError("Usage: python seal_schema_solution.py <config-path>")
    config_path = Path(sys.argv[1]).resolve()
    root = config_path.parent.parent
    config = json.loads(config_path.read_text(encoding="utf-8"))
    solution = config["solution"]
    artifact = (root / solution["schemaArtifactPath"]).resolve()
    contract_path = (root / solution["schemaContractPath"]).resolve()
    if not artifact.is_file():
        raise RuntimeError("Schema solution artifact was not exported.")

    prerequisite_tables = [item for item in config["data"]["tables"] if item.get("includeInSchemaPrerequisite", True)]
    relationships = [
        f"{item['fromTable']}_{item['lookupName']}"
        for item in config["data"]["relationships"]
    ]
    with zipfile.ZipFile(artifact) as archive:
        package_text = "\n".join(
            archive.read(name).decode("utf-8", errors="ignore")
            for name in archive.namelist()
        )
    missing = [item["logicalName"] for item in prerequisite_tables if item["logicalName"].lower() not in package_text.lower()]
    if missing:
        raise RuntimeError("Schema export is missing configured tables: " + ", ".join(missing))

    contract_path.write_text(json.dumps({
        "schemaUniqueName": solution["schemaUniqueName"],
        "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        "tables": [item["logicalName"] for item in prerequisite_tables],
        "relationships": relationships,
    }, indent=2) + "\n", encoding="utf-8")
    print(contract_path)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
