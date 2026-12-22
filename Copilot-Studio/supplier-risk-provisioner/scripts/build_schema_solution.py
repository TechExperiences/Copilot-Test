#!/usr/bin/env python3
"""Create/refresh the schema-only solution used before Copilot workflow import."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key] = value.strip().strip('"').strip("'")


def request(base: str, token: str, path: str, method: str = "GET", body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json", "OData-Version": "4.0", "OData-MaxVersion": "4.0"}
    if data is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    response = urlopen(Request(f"{base.rstrip('/')}/api/data/v9.2{path}", data=data, method=method, headers=headers), timeout=90)
    raw = response.read().decode("utf-8")
    return json.loads(raw) if raw else {}


def main() -> None:
    if len(sys.argv) != 3:
        raise RuntimeError("Usage: python build_schema_solution.py <config-path> <golden-environment-url>")
    root = Path(__file__).resolve().parent.parent
    load_dotenv(root / ".env")
    config = json.loads(Path(sys.argv[1]).resolve().read_text(encoding="utf-8"))
    solution = config["solution"]
    tenant = os.environ[config["project"]["servicePrincipal"]["tenantIdEnvironmentVariable"]]
    client_id = os.environ[config["project"]["servicePrincipal"]["applicationIdEnvironmentVariable"]]
    secret = os.environ[config["project"]["servicePrincipal"]["clientSecretEnvironmentVariable"]]
    base = sys.argv[2].rstrip("/")
    token_body = f"client_id={client_id}&client_secret={quote(secret)}&scope={quote(base + '/.default')}&grant_type=client_credentials".encode()
    token = json.loads(urlopen(Request(f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token", data=token_body, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"}), timeout=60).read().decode())["access_token"]

    unique_name = solution["schemaUniqueName"]
    existing = request(base, token, "/solutions?$select=solutionid&$filter=" + quote(f"uniquename eq '{unique_name}'", safe="?$=&'"))["value"]
    if not existing:
        publisher = request(base, token, "/publishers?$select=publisherid&$filter=uniquename%20eq%20%27SupplierRiskAutomation%27")["value"]
        if len(publisher) != 1:
            raise RuntimeError("The SupplierRiskAutomation publisher was not found exactly once in the golden environment.")
        request(base, token, "/solutions", "POST", {
            "uniquename": unique_name,
            "friendlyname": "Supplier Risk Schema Prerequisite",
            "version": "1.0.0.0",
            "publisherid@odata.bind": f"/publishers({publisher[0]['publisherid']})",
        })

    prerequisite_tables = [item for item in config["data"]["tables"] if item.get("includeInSchemaPrerequisite", True)]
    for table in prerequisite_tables:
        metadata = request(base, token, f"/EntityDefinitions(LogicalName='{table['logicalName']}')?$select=MetadataId")
        request(base, token, "/AddSolutionComponent", "POST", {
            "ComponentId": metadata["MetadataId"], "ComponentType": 1,
            "SolutionUniqueName": unique_name, "AddRequiredComponents": True,
            "DoNotIncludeSubcomponents": False,
        })
    print(json.dumps({"schemaUniqueName": unique_name, "tables": [item["logicalName"] for item in prerequisite_tables]}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
