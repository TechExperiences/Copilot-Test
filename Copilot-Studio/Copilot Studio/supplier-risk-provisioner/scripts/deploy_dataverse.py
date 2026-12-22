#!/usr/bin/env python3
"""Create Dataverse schema and load the Supplier Risk seed data."""

from __future__ import annotations

import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class DataverseError(RuntimeError):
    pass


HTTP_TIMEOUT_SECONDS = 60
ODATA_URL_SAFE_CHARACTERS = "/()?=$&,'@:+%"


def label(value: str) -> dict:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.Label",
        "LocalizedLabels": [
            {
                "@odata.type": "Microsoft.Dynamics.CRM.LocalizedLabel",
                "Label": value,
                "LanguageCode": 1033,
            }
        ],
    }


def pascal(value: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in re.sub(r"[^A-Za-z0-9]+", " ", value).strip().split())


def encode_relative_path(relative_path: str) -> str:
    """Encode dynamic OData paths while retaining OData operators and existing escapes."""
    if any(ord(character) < 32 or ord(character) == 127 for character in relative_path):
        raise DataverseError("Dataverse request path contains an invalid control character.")
    return quote(relative_path, safe=ODATA_URL_SAFE_CHARACTERS)


class DataverseClient:
    def __init__(self, environment_url: str, access_token: str):
        self.api_root = f"{environment_url.rstrip('/')}/api/data/v9.2"
        self.access_token = access_token

    def request(self, relative_path: str, method: str = "GET", body: dict | None = None, headers: dict | None = None):
        encoded_relative_path = encode_relative_path(relative_path)
        request_headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0",
            **(headers or {}),
        }
        data = None
        if body is not None:
            request_headers["Content-Type"] = "application/json; charset=utf-8"
            data = json.dumps(body).encode("utf-8")
        request = Request(f"{self.api_root}{encoded_relative_path}", data=data, method=method, headers=request_headers)
        try:
            with urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
                content = response.read().decode("utf-8")
                return json.loads(content) if content else None
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise DataverseError(f"{method} {relative_path} failed ({error.code}): {detail}") from error

    def text(self, relative_path: str) -> str:
        """Retrieve OData CSDL metadata, which is XML rather than JSON."""
        request = Request(
            f"{self.api_root}{encode_relative_path(relative_path)}",
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "application/xml",
                "OData-MaxVersion": "4.0",
                "OData-Version": "4.0",
            },
        )
        try:
            with urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
                return response.read().decode("utf-8")
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise DataverseError(f"GET {relative_path} failed ({error.code}): {detail}") from error


def attribute_definition(column: dict) -> dict:
    base = {"SchemaName": column["schemaName"], "DisplayName": label(column["sourceName"]), "RequiredLevel": {"Value": "None"}}
    if column["type"] == "Boolean":
        return {**base, "@odata.type": "Microsoft.Dynamics.CRM.BooleanAttributeMetadata", "OptionSet": {"TrueOption": {"Value": 1, "Label": label("Yes")}, "FalseOption": {"Value": 0, "Label": label("No")}}}
    if column["type"] == "WholeNumber":
        return {**base, "@odata.type": "Microsoft.Dynamics.CRM.IntegerAttributeMetadata", "MinValue": -2147483648, "MaxValue": 2147483647}
    if column["type"] == "DateOnly":
        return {**base, "@odata.type": "Microsoft.Dynamics.CRM.DateTimeAttributeMetadata", "Format": "DateOnly"}
    return {**base, "@odata.type": "Microsoft.Dynamics.CRM.StringAttributeMetadata", "FormatName": {"Value": "Text"}, "MaxLength": min(max(column["maxLength"], 100), 4000)}


def main() -> None:
    if len(sys.argv) != 3:
        raise RuntimeError("Usage: python deploy_dataverse.py <manifest-path> <environment-url>")
    access_token = os.environ.get("DATAVERSE_ACCESS_TOKEN")
    if not access_token:
        raise RuntimeError("DATAVERSE_ACCESS_TOKEN must contain an access token for the target Dataverse environment.")
    manifest = json.loads(Path(sys.argv[1]).resolve().read_text(encoding="utf-8"))
    client = DataverseClient(sys.argv[2], access_token)
    relation_sources = {f"{item['fromTable']}:{item['fromColumn']}" for item in manifest["relationships"]}
    entity_sets: dict[str, str] = {}
    record_ids: dict[str, str] = {}
    relationship_navigation_properties: dict[str, str] = {}

    def metadata(logical_name: str) -> dict:
        return client.request(f"/EntityDefinitions(LogicalName='{logical_name}')?$select=MetadataId,LogicalName,EntitySetName,PrimaryNameAttribute,PrimaryIdAttribute")

    def wait_for_metadata(logical_name: str, timeout_seconds: int = 300) -> dict:
        """Dataverse accepts entity creation before metadata is queryable."""
        deadline = time.monotonic() + timeout_seconds
        while True:
            try:
                return metadata(logical_name)
            except DataverseError as error:
                if "(404)" not in str(error):
                    raise
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"Dataverse did not expose metadata for '{logical_name}' within {timeout_seconds} seconds.") from error
                time.sleep(5)

    def wait_for_navigation_property(relation: dict, timeout_seconds: int = 300) -> str:
        """Resolve a lookup only after Dataverse publishes it to the data-service CSDL."""
        deadline = time.monotonic() + timeout_seconds
        relationship_key = f"{relation['fromTable']}:{relation['lookupName']}"
        while True:
            filter_expression = quote(f"ReferencingAttribute eq '{relation['lookupName']}'", safe="'")
            response = client.request(
                f"/EntityDefinitions(LogicalName='{relation['fromTable']}')/ManyToOneRelationships"
                f"?$select=ReferencingAttribute,ReferencingEntityNavigationPropertyName"
                f"&$filter={filter_expression}"
            )
            match = next((
                item for item in response.get("value", [])
                if item.get("ReferencingAttribute") == relation["lookupName"]
                and item.get("ReferencingEntityNavigationPropertyName")
            ), None)
            if match and navigation_property_is_published(relation["fromTable"], match["ReferencingEntityNavigationPropertyName"]):
                navigation_property = match["ReferencingEntityNavigationPropertyName"]
                relationship_navigation_properties[relationship_key] = navigation_property
                return navigation_property
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Dataverse did not expose the OData navigation property for '{relationship_key}' within {timeout_seconds} seconds.")
            time.sleep(5)

    def navigation_property_is_published(entity_logical_name: str, navigation_property: str) -> bool:
        """Relationship metadata can arrive before the Web API accepts @odata.bind for it."""
        try:
            metadata = ET.fromstring(client.text("/$metadata"))
        except (DataverseError, ET.ParseError):
            return False
        for entity in metadata.iter():
            if entity.tag.rsplit("}", 1)[-1] != "EntityType" or entity.attrib.get("Name") != entity_logical_name:
                continue
            return any(
                child.tag.rsplit("}", 1)[-1] == "NavigationProperty"
                and child.attrib.get("Name") == navigation_property
                for child in entity
            )
        return False

    def ensure_table(table: dict) -> None:
        try:
            existing = metadata(table["logicalName"])
            entity_sets[table["logicalName"]] = existing["EntitySetName"]
            print(f"Table exists: {table['logicalName']}")
            return
        except DataverseError as error:
            if "(404)" not in str(error):
                raise
        prefix, _, tail = table["logicalName"].partition("_")
        primary_schema = f"{prefix}_{pascal(tail)}Name"
        attributes = [
            attribute_definition(column)
            for column in table["columns"]
            if not column.get("systemManaged", False)
            and f"{table['logicalName']}:{column['sourceName']}" not in relation_sources
        ]
        attributes.insert(0, {"@odata.type": "Microsoft.Dynamics.CRM.StringAttributeMetadata", "SchemaName": primary_schema, "DisplayName": label(f"{table['displayName']} Name"), "RequiredLevel": {"Value": "None"}, "MaxLength": 250, "FormatName": {"Value": "Text"}, "IsPrimaryName": True})
        client.request("/EntityDefinitions", "POST", {
            "@odata.type": "Microsoft.Dynamics.CRM.EntityMetadata",
            "SchemaName": f"{prefix}_{pascal(tail)}",
            "DisplayName": label(table["displayName"]),
            "DisplayCollectionName": label(f"{table['displayName']}s"),
            "OwnershipType": "UserOwned",
            "IsActivity": False,
            "HasActivities": False,
            "HasNotes": False,
            "Attributes": attributes,
        })
        created = wait_for_metadata(table["logicalName"])
        entity_sets[table["logicalName"]] = created["EntitySetName"]
        print(f"Created table: {table['logicalName']}")

    def ensure_publishers() -> None:
        """Register any source publisher prefix before preserving its logical names."""
        publishers: dict[str, dict] = {}
        for table in manifest["tables"]:
            publisher = table.get("publisher")
            if publisher:
                publishers[publisher["customizationPrefix"]] = publisher
        for prefix, publisher in publishers.items():
            existing = client.request(
                f"/publishers?$select=publisherid,uniquename,customizationprefix"
                f"&$filter=customizationprefix eq '{prefix}'"
            ).get("value", [])
            if len(existing) > 1:
                raise RuntimeError(f"More than one Dataverse publisher uses prefix '{prefix}'.")
            if existing:
                print(f"Publisher exists: {prefix}")
                continue
            client.request("/publishers", "POST", {
                "uniquename": publisher["uniqueName"],
                "friendlyname": publisher["friendlyName"],
                "customizationprefix": prefix,
            })
            print(f"Created publisher: {prefix}")

    def ensure_relationship(relation: dict) -> None:
        try:
            client.request(f"/EntityDefinitions(LogicalName='{relation['fromTable']}')/Attributes(LogicalName='{relation['lookupName']}')?$select=LogicalName")
            wait_for_navigation_property(relation)
            return
        except DataverseError as error:
            if "(404)" not in str(error):
                raise
        prefix, _, tail = relation["lookupName"].partition("_")
        relationship_schema = f"{relation['fromTable']}_{relation['lookupName']}"
        client.request("/RelationshipDefinitions", "POST", {
            "@odata.type": "Microsoft.Dynamics.CRM.OneToManyRelationshipMetadata",
            "SchemaName": relationship_schema,
            "ReferencedEntity": relation["toTable"],
            "ReferencingEntity": relation["fromTable"],
            "Lookup": {
                "@odata.type": "Microsoft.Dynamics.CRM.LookupAttributeMetadata",
                "SchemaName": f"{prefix}_{pascal(tail)}",
                "DisplayName": label(pascal(tail)),
                "RequiredLevel": {"Value": "None"},
            },
        })
        wait_for_navigation_property(relation)
        print(f"Created lookup: {relation['fromTable']}.{relation['lookupName']}")

    def ordered_tables() -> list[str]:
        remaining = {table["logicalName"] for table in manifest["tables"]}
        ordered = []
        while remaining:
            next_name = next((name for name in remaining if not any(item["fromTable"] == name and item["toTable"] in remaining for item in manifest["relationships"])), None)
            if next_name is None:
                raise RuntimeError("Relationship graph contains a cycle.")
            ordered.append(next_name)
            remaining.remove(next_name)
        return ordered

    def value_for_column(value: str, column_type: str):
        if column_type == "Boolean":
            return value.lower() in {"yes", "true"}
        if column_type == "WholeNumber":
            return int(value)
        return value

    def odata_literal(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

    def create_rows(table: dict) -> None:
        if not table["rows"]:
            print(f"Loaded 0 rows into {table['logicalName']} (schema-only source)")
            return
        entity_set = entity_sets[table["logicalName"]]
        table_metadata = metadata(table["logicalName"])
        primary_attribute = table_metadata["PrimaryNameAttribute"]
        primary_id_attribute = table_metadata["PrimaryIdAttribute"]
        relationships = [item for item in manifest["relationships"] if item["fromTable"] == table["logicalName"]]
        primary_key_column = next(column for column in table["columns"] if column["sourceName"] == table["primaryKeyColumn"])
        for row in table["rows"]:
            payload = {primary_attribute: row[table["primaryKeyColumn"]]}
            for column in table["columns"]:
                value = row.get(column["sourceName"], "")
                if not value or f"{table['logicalName']}:{column['sourceName']}" in relation_sources:
                    continue
                payload[column["logicalName"]] = value_for_column(value, column["type"])
            for relationship in relationships:
                target_table = next(item for item in manifest["tables"] if item["logicalName"] == relationship["toTable"])
                target_row = next((item for item in target_table["rows"] if item[relationship["toColumn"]] == row[relationship["fromColumn"]]), None)
                if target_row is None:
                    raise RuntimeError(f"Cannot resolve {table['logicalName']}.{relationship['fromColumn']} value '{row[relationship['fromColumn']]}'")
                target_id = record_ids[f"{relationship['toTable']}:{target_row[target_table['primaryKeyColumn']]}"]
                relationship_key = f"{relationship['fromTable']}:{relationship['lookupName']}"
                navigation_property = relationship_navigation_properties[relationship_key]
                payload[f"{navigation_property}@odata.bind"] = f"/{entity_sets[relationship['toTable']]}({target_id})"
            existing = client.request(
                f"/{entity_set}?$select={primary_id_attribute}&$filter={primary_key_column['logicalName']} eq {odata_literal(row[table['primaryKeyColumn']])}"
            ).get("value", [])
            if len(existing) > 1:
                raise RuntimeError(
                    f"Cannot upsert {table['logicalName']} row '{row[table['primaryKeyColumn']]}': the configured primary key column is not unique."
                )
            if existing:
                record_id = existing[0].get(primary_id_attribute)
                client.request(f"/{entity_set}({record_id})", "PATCH", payload, {"If-Match": "*"})
            else:
                created = client.request(f"/{entity_set}", "POST", payload, {"Prefer": "return=representation"})
                record_id = created.get(primary_id_attribute)
            if not isinstance(record_id, str) or not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", record_id):
                raise RuntimeError(f"Dataverse did not return the expected GUID field '{primary_id_attribute}' for {table['logicalName']}.")
            record_ids[f"{table['logicalName']}:{row[table['primaryKeyColumn']]}"] = record_id
        print(f"Loaded {table['rowCount']} rows into {table['logicalName']}")

    ensure_publishers()
    for table in manifest["tables"]:
        ensure_table(table)
    for relationship in manifest["relationships"]:
        ensure_relationship(relationship)
    tables_by_name = {table["logicalName"]: table for table in manifest["tables"]}
    for logical_name in ordered_tables():
        create_rows(tables_by_name[logical_name])
    print("Dataverse schema and data deployment completed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
