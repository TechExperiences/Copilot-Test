#!/usr/bin/env python3
"""Wait until all imported custom tables are resolvable by logical name."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def request(base: str, token: str, path: str) -> dict:
    response = urlopen(Request(f"{base.rstrip('/')}/api/data/v9.2{path}", headers={"Authorization": f"Bearer {token}", "Accept": "application/json"}), timeout=60)
    return json.loads(response.read().decode("utf-8"))


def main() -> None:
    if len(sys.argv) != 3:
        raise RuntimeError("Usage: python wait_for_dataverse_schema.py <config-path> <environment-url>")
    token = os.environ.get("DATAVERSE_ACCESS_TOKEN")
    if not token:
        raise RuntimeError("DATAVERSE_ACCESS_TOKEN is required.")
    config = json.loads(Path(sys.argv[1]).resolve().read_text(encoding="utf-8"))
    prerequisite_tables = [item for item in config["data"]["tables"] if item.get("includeInSchemaPrerequisite", True)]
    pending = {item["logicalName"] for item in prerequisite_tables}
    deadline = time.monotonic() + 600
    while pending and time.monotonic() < deadline:
        for logical_name in list(pending):
            try:
                item = request(sys.argv[2], token, f"/EntityDefinitions(LogicalName='{logical_name}')?$select=MetadataId,EntitySetName")
                if item.get("MetadataId") and item.get("EntitySetName"):
                    pending.remove(logical_name)
            except HTTPError as error:
                if error.code != 404:
                    raise
        if pending:
            time.sleep(10)
    if pending:
        raise RuntimeError("Imported schema did not become resolvable in ten minutes: " + ", ".join(sorted(pending)))
    print("Dataverse schema is resolvable: " + ", ".join(sorted(item["logicalName"] for item in prerequisite_tables)))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
