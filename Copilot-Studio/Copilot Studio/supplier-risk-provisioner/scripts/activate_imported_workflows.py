#!/usr/bin/env python3
"""Activate solution-imported cloud workflows and verify their live Dataverse state."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen


def request(base_url: str, token: str, path: str, method: str = "GET", body: dict | None = None) -> dict | None:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0",
        "If-Match": "*",
    }
    if data is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    response = urlopen(Request(f"{base_url.rstrip('/')}/api/data/v9.2{path}", data=data, method=method, headers=headers), timeout=60)
    content = response.read().decode("utf-8")
    return json.loads(content) if content else None


def odata_literal(value: str) -> str:
    return value.replace("'", "''")


def main() -> None:
    if len(sys.argv) != 3:
        raise RuntimeError("Usage: python activate_imported_workflows.py <configuration-path> <environment-url>")
    token = os.environ.get("DATAVERSE_ACCESS_TOKEN")
    if not token:
        raise RuntimeError("DATAVERSE_ACCESS_TOKEN must contain a Dataverse token before workflow activation.")
    config = json.loads(Path(sys.argv[1]).resolve().read_text(encoding="utf-8"))
    environment_url = sys.argv[2]
    for workflow in config["workflows"]:
        name = workflow["displayName"]
        path = "/workflows?$select=workflowid,name,statecode,statuscode&$filter=" + quote(
            f"name eq '{odata_literal(name)}'", safe="?$=&'"
        )
        rows = request(environment_url, token, path).get("value", [])
        if len(rows) != 1:
            raise RuntimeError(f"Expected exactly one imported workflow named '{name}', found {len(rows)}.")
        item = rows[0]
        if item.get("statecode") != 0 or item.get("statuscode") != 1:
            request(environment_url, token, f"/workflows({item['workflowid']})", "PATCH", {"statecode": 0, "statuscode": 1})
        verified = request(environment_url, token, f"/workflows({item['workflowid']})?$select=name,statecode,statuscode")
        if verified.get("statecode") != 0 or verified.get("statuscode") != 1:
            raise RuntimeError(f"Workflow '{name}' remains inactive after activation.")
        print(f"Workflow activated: {name}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
