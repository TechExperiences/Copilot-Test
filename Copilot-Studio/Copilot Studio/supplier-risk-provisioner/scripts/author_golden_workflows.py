#!/usr/bin/env python3
"""Author the two real Dataverse-backed workflow drafts in the golden environment."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from copilot_mcp_call import McpClient


CONNECTOR_ID = "shared_commondataserviceforapps"
API_ID = "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps"
SCHEMA_URL = "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#"


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ[key] = value.strip().strip('"').strip("'")


def text_payload(result: dict) -> dict:
    content = result.get("content", [])
    if not content or content[0].get("type") != "text":
        raise RuntimeError("Copilot Studio MCP returned no readable response.")
    return json.loads(content[0]["text"])


def action_list_rows(connection_key: str, entity_set: str, *, select: str | None = None, filter_expression: str | None = None, fetch_xml: str | None = None, run_after: dict | None = None, node_id: str) -> dict:
    parameters: dict = {"entityName": entity_set}
    if select:
        parameters["$select"] = select
    if filter_expression:
        parameters["$filter"] = filter_expression
    if fetch_xml:
        parameters["fetchXml"] = fetch_xml
    return {
        "type": "OpenApiConnection",
        "inputs": {
            "host": {"apiId": API_ID, "connectionName": connection_key, "operationId": "ListRecords"},
            "parameters": parameters,
        },
        "runAfter": run_after or {},
        "metadata": {"nodeId": node_id},
    }


def action_compose(inputs: dict, *, run_after: dict, node_id: str) -> dict:
    return {
        "type": "Compose",
        "inputs": inputs,
        "runAfter": run_after,
        "metadata": {"nodeId": node_id},
    }


def skills_response(body: dict, properties: dict, run_after: dict, node_id: str) -> dict:
    return {
        "type": "Response",
        "kind": "Skills",
        "inputs": {"statusCode": 200, "schema": {"type": "object", "properties": properties}, "body": body},
        "runAfter": run_after,
        "metadata": {"nodeId": node_id},
    }


def definition_base(trigger_properties: dict, required: list[str]) -> dict:
    return {
        "$schema": SCHEMA_URL,
        "contentVersion": "1.0.0.0",
        "parameters": {
            "$authentication": {"type": "SecureObject", "defaultValue": {}},
            "$connections": {"type": "Object", "defaultValue": {}},
        },
        "triggers": {
            "manual": {
                "type": "Request",
                "kind": "Skills",
                "inputs": {"schema": {"type": "object", "properties": trigger_properties, "required": required}},
            }
        },
        "actions": {},
        "outputs": {},
    }


def escaped_trigger_value(input_name: str, missing_value: str) -> str:
    """Return an XML-safe dynamic value without ever querying the whole table."""
    return (
        f"if(empty(triggerBody()?['{input_name}']), '{missing_value}', "
        f"replace(triggerBody()?['{input_name}'], '''', '&apos;'))"
    )


def priority_fetch_xml(prefix: str, supplier_filter: tuple[str, str], facility_filter: tuple[str, str], suffix: str) -> str:
    """Use SupplierID when given; otherwise resolve all context through FacilityName."""
    supplier_value = escaped_trigger_value("SupplierID", "__no_supplier_requested__")
    facility_value = escaped_trigger_value("FacilityName", "__no_facility_requested__")
    return (
        f"@concat('{prefix}', if(empty(triggerBody()?['SupplierID']), "
        f"concat('{facility_filter[0]}', {facility_value}, '{facility_filter[1]}'), "
        f"concat('{supplier_filter[0]}', {supplier_value}, '{supplier_filter[1]}')), '{suffix}')"
    )


def supplier_risk_workflow(connection_key: str, connections: dict) -> dict:
    definition = definition_base(
        {
            "SupplierID": {"type": "string", "description": "Optional external supplier identifier, for example SUP-A."},
            "FacilityName": {"type": "string", "description": "Optional exact facility name, for example Site West."},
            "RiskScope": {
                "type": "string",
                "description": "Supplier, Facility, or Supplier and Facility.",
                "default": "Supplier and Facility",
            },
        },
        [],
    )
    # This branch deliberately matches the approved Studio canvas: each List
    # rows action uses its default row limit and leaves Select/Filter/Sort/
    # FetchXML empty; each Compose serializes that action's value array.
    definition["actions"] = {
        "Get_Facility_Master": action_list_rows(connection_key, "sra_facilitymasters", node_id="Get_Facility_Master"),
        "Get_Supplier_Risk_Assessments": action_list_rows(connection_key, "sra_supplierriskassessments", node_id="Get_Supplier_Risk_Assessments"),
        "Get_Facility_Risk_Assessments": action_list_rows(connection_key, "sra_facilityriskassessments", node_id="Get_Facility_Risk_Assessments"),
        "Get_Supplier_Master": action_list_rows(connection_key, "sra_suppliermasters", node_id="Get_Supplier_Master"),
        "Compose_Facility_Profile": action_compose("@string(body('Get_Facility_Master')?['value'])", run_after={"Get_Facility_Master": ["Succeeded"]}, node_id="Compose_Facility_Profile"),
        "Compose_Supplier_Risk": action_compose("@string(body('Get_Supplier_Risk_Assessments')?['value'])", run_after={"Get_Supplier_Risk_Assessments": ["Succeeded"]}, node_id="Compose_Supplier_Risk"),
        "Compose_Facility_Risk": action_compose("@string(body('Get_Facility_Risk_Assessments')?['value'])", run_after={"Get_Facility_Risk_Assessments": ["Succeeded"]}, node_id="Compose_Facility_Risk"),
        "Compose_Supplier_Profile": action_compose("@string(body('Get_Supplier_Master')?['value'])", run_after={"Get_Supplier_Master": ["Succeeded"]}, node_id="Compose_Supplier_Profile"),
        "Respond_to_Agent": skills_response(
            {
                "SupplierProfile": "@outputs('Compose_Supplier_Profile')",
                "FacilityProfile": "@outputs('Compose_Facility_Profile')",
                "SupplierRisk": "@outputs('Compose_Supplier_Risk')",
                "FacilityRisk": "@outputs('Compose_Facility_Risk')",
                "RiskSources": "@concat(outputs('Compose_Supplier_Risk'), outputs('Compose_Facility_Risk'))",
            },
            {"SupplierProfile": {"type": "string"}, "FacilityProfile": {"type": "string"}, "SupplierRisk": {"type": "string"}, "FacilityRisk": {"type": "string"}, "RiskSources": {"type": "string"}},
            {"Compose_Supplier_Profile": ["Succeeded"], "Compose_Facility_Profile": ["Succeeded"], "Compose_Supplier_Risk": ["Succeeded"], "Compose_Facility_Risk": ["Succeeded"]},
            "Respond_to_Agent",
        ),
    }
    return {"displayName": "Get Supplier Risk Context", "connections": connections, "definition": definition}

    supplier_fetch = priority_fetch_xml(
        "<fetch top=''50'' distinct=''true''><entity name=''sra_suppliermaster''>"
        "<attribute name=''sra_suppliermasterid''/><attribute name=''sra_supplierid''/><attribute name=''sra_suppliername''/>"
        "<attribute name=''sra_legalentityname''/><attribute name=''sra_registrationnumber''/><attribute name=''sra_country''/>"
        "<attribute name=''sra_supplierstatus''/><attribute name=''sra_contactemail''/>"
        "<link-entity name=''sra_facilitymaster'' from=''sra_supplier'' to=''sra_suppliermasterid'' link-type=''outer'' alias=''facility''>"
        "<attribute name=''sra_facilityname''/></link-entity>",
        ("<filter><condition attribute=''sra_supplierid'' operator=''eq'' value=''", "'' /></filter>"),
        ("<filter><condition entityname=''facility'' attribute=''sra_facilityname'' operator=''eq'' value=''", "'' /></filter>"),
        "</entity></fetch>",
    )
    facility_fetch = priority_fetch_xml(
        "<fetch top=''50'' distinct=''true''><entity name=''sra_facilitymaster''>"
        "<attribute name=''sra_facilitymasterid''/><attribute name=''sra_facilityid''/><attribute name=''sra_facilityname''/>"
        "<attribute name=''sra_facilityaddress''/><attribute name=''sra_country''/><attribute name=''sra_facilitystatus''/><attribute name=''sra_supplier''/>"
        "<link-entity name=''sra_suppliermaster'' from=''sra_suppliermasterid'' to=''sra_supplier'' link-type=''outer'' alias=''supplier''>"
        "<attribute name=''sra_supplierid''/><attribute name=''sra_suppliername''/></link-entity>",
        ("<filter><condition entityname=''supplier'' attribute=''sra_supplierid'' operator=''eq'' value=''", "'' /></filter>"),
        ("<filter><condition attribute=''sra_facilityname'' operator=''eq'' value=''", "'' /></filter>"),
        "</entity></fetch>",
    )
    supplier_risk_fetch = priority_fetch_xml(
        "<fetch top=''50'' distinct=''true''><entity name=''sra_supplierriskassessment''>"
        "<attribute name=''sra_assessmentid''/><attribute name=''sra_assessmentname''/><attribute name=''sra_riskcategory''/>"
        "<attribute name=''sra_risklevel''/><attribute name=''sra_riskdescription''/><attribute name=''sra_evidencereference''/>"
        "<attribute name=''sra_assessmentdate''/><attribute name=''sra_reviewstatus''/><attribute name=''sra_reviewedby''/><attribute name=''sra_reviewnotes''/>"
        "<link-entity name=''sra_suppliermaster'' from=''sra_suppliermasterid'' to=''sra_supplier'' link-type=''inner'' alias=''supplier''>"
        "<attribute name=''sra_supplierid''/><attribute name=''sra_suppliername''/>"
        "<link-entity name=''sra_facilitymaster'' from=''sra_supplier'' to=''sra_suppliermasterid'' link-type=''outer'' alias=''facility''>"
        "<attribute name=''sra_facilityname''/></link-entity></link-entity>",
        ("<filter><condition entityname=''supplier'' attribute=''sra_supplierid'' operator=''eq'' value=''", "'' /></filter>"),
        ("<filter><condition entityname=''facility'' attribute=''sra_facilityname'' operator=''eq'' value=''", "'' /></filter>"),
        "</entity></fetch>",
    )
    facility_risk_fetch = priority_fetch_xml(
        "<fetch top=''50'' distinct=''true''><entity name=''sra_facilityriskassessment''>"
        "<attribute name=''sra_assessmentid''/><attribute name=''sra_facilityriskassessmentname''/><attribute name=''sra_riskcategory''/>"
        "<attribute name=''sra_risklevel''/><attribute name=''sra_riskdescription''/><attribute name=''sra_evidencereference''/>"
        "<attribute name=''sra_assessmentdate''/><attribute name=''sra_reviewstatus''/><attribute name=''sra_reviewedby''/><attribute name=''sra_reviewnotes''/>"
        "<link-entity name=''sra_facilitymaster'' from=''sra_facilitymasterid'' to=''sra_facility'' link-type=''inner'' alias=''facility''>"
        "<attribute name=''sra_facilityid''/><attribute name=''sra_facilityname''/><attribute name=''sra_supplier''/>"
        "<link-entity name=''sra_suppliermaster'' from=''sra_suppliermasterid'' to=''sra_supplier'' link-type=''outer'' alias=''supplier''>"
        "<attribute name=''sra_supplierid''/><attribute name=''sra_suppliername''/></link-entity></link-entity>",
        ("<filter><condition entityname=''supplier'' attribute=''sra_supplierid'' operator=''eq'' value=''", "'' /></filter>"),
        ("<filter><condition entityname=''facility'' attribute=''sra_facilityname'' operator=''eq'' value=''", "'' /></filter>"),
        "</entity></fetch>",
    )
    definition["actions"] = {
        "Get_Supplier_Master": action_list_rows(
            connection_key,
            "sra_suppliermasters",
            fetch_xml=supplier_fetch,
            node_id="Get_Supplier_Master",
        ),
        "Get_Facility_Master": action_list_rows(
            connection_key,
            "sra_facilitymasters",
            fetch_xml=facility_fetch,
            node_id="Get_Facility_Master",
        ),
        "Get_Supplier_Risk_Assessments": action_list_rows(
            connection_key,
            "sra_supplierriskassessments",
            fetch_xml=supplier_risk_fetch,
            node_id="Get_Supplier_Risk_Assessments",
        ),
        "Get_Facility_Risk_Assessments": action_list_rows(
            connection_key,
            "sra_facilityriskassessments",
            fetch_xml=facility_risk_fetch,
            node_id="Get_Facility_Risk_Assessments",
        ),
        "Compose_Supplier_Profile": action_compose(
            {
                "requestedSupplierId": "@triggerBody()?['SupplierID']",
                "records": "@body('Get_Supplier_Master')?['value']",
                "missingInformation": "@empty(body('Get_Supplier_Master')?['value'])",
                "humanReviewRequired": "@empty(body('Get_Supplier_Master')?['value'])",
            },
            run_after={"Get_Supplier_Master": ["Succeeded"]},
            node_id="Compose_Supplier_Profile",
        ),
        "Compose_Facility_Profile": action_compose(
            {
                "requestedFacilityName": "@triggerBody()?['FacilityName']",
                "records": "@body('Get_Facility_Master')?['value']",
                "relationshipValidation": "@if(or(empty(triggerBody()?['SupplierID']), empty(triggerBody()?['FacilityName'])), 'Not evaluated', if(or(empty(body('Get_Supplier_Master')?['value']), empty(body('Get_Facility_Master')?['value'])), 'Not found', if(equals(first(body('Get_Supplier_Master')?['value'])?['sra_suppliermasterid'], first(body('Get_Facility_Master')?['value'])?['_sra_supplier_value']), 'Match', 'Mismatch')))",
                "humanReviewRequired": "@or(empty(body('Get_Facility_Master')?['value']), and(not(empty(triggerBody()?['SupplierID'])), not(empty(triggerBody()?['FacilityName'])), not(equals(first(body('Get_Supplier_Master')?['value'])?['sra_suppliermasterid'], first(body('Get_Facility_Master')?['value'])?['_sra_supplier_value']))))",
            },
            run_after={"Get_Facility_Master": ["Succeeded"], "Get_Supplier_Master": ["Succeeded"]},
            node_id="Compose_Facility_Profile",
        ),
        "Compose_Supplier_Risk": action_compose(
            {
                "assessments": "@body('Get_Supplier_Risk_Assessments')?['value']",
                "authorityRule": "Only Review Status = Approved is authoritative for a recorded risk rating. Other statuses are context only.",
                "missingInformation": "@empty(body('Get_Supplier_Risk_Assessments')?['value'])",
            },
            run_after={"Get_Supplier_Risk_Assessments": ["Succeeded"]},
            node_id="Compose_Supplier_Risk",
        ),
        "Compose_Facility_Risk": action_compose(
            {
                "assessments": "@body('Get_Facility_Risk_Assessments')?['value']",
                "authorityRule": "Only Review Status = Approved is authoritative for a recorded risk rating. Other statuses are context only.",
                "missingInformation": "@empty(body('Get_Facility_Risk_Assessments')?['value'])",
            },
            run_after={"Get_Facility_Risk_Assessments": ["Succeeded"]},
            node_id="Compose_Facility_Risk",
        ),
        "Respond_to_Agent": skills_response(
            {
                "SupplierProfile": "@outputs('Compose_Supplier_Profile')",
                "FacilityProfile": "@outputs('Compose_Facility_Profile')",
                "SupplierRisk": "@outputs('Compose_Supplier_Risk')",
                "FacilityRisk": "@outputs('Compose_Facility_Risk')",
                "RiskSources": {
                    "requestedRiskScope": "@coalesce(triggerBody()?['RiskScope'], 'Supplier and Facility')",
                    "supplierAssessmentSources": "@body('Get_Supplier_Risk_Assessments')?['value']",
                    "facilityAssessmentSources": "@body('Get_Facility_Risk_Assessments')?['value']",
                    "relationshipRule": "A requested supplier and facility must be linked in Dataverse. A mismatch requires human review.",
                },
            },
            {
                "SupplierProfile": {"type": "object"},
                "FacilityProfile": {"type": "object"},
                "SupplierRisk": {"type": "object"},
                "FacilityRisk": {"type": "object"},
                "RiskSources": {"type": "object"},
            },
            {
                "Compose_Supplier_Profile": ["Succeeded"],
                "Compose_Facility_Profile": ["Succeeded"],
                "Compose_Supplier_Risk": ["Succeeded"],
                "Compose_Facility_Risk": ["Succeeded"],
            },
            "Respond_to_Agent",
        ),
    }
    return {"displayName": "Get Supplier Risk Context", "connections": connections, "definition": definition}


def procurement_workflow(connection_key: str, connections: dict) -> dict:
    definition = definition_base({}, [])
    definition["actions"] = {
        "List_rows": action_list_rows(connection_key, "sra_rfprequirements", node_id="List_rows"),
        "Compose": action_compose("@string(body('List_rows')?['value'])", run_after={"List_rows": ["Succeeded"]}, node_id="Compose"),
        "Respond_to_Agent": skills_response(
            {"ProcurementData": "@outputs('Compose')"},
            {"ProcurementData": {"type": "string"}},
            {"Compose": ["Succeeded"]},
            "Respond_to_Agent",
        ),
    }
    return {"displayName": "Dataverse Procurement Data", "connections": connections, "definition": definition}


def call(client: McpClient, tool: str, arguments: dict) -> dict:
    return text_payload(client.request("tools/call", {"name": tool, "arguments": arguments}))


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env")
    expected_environment = os.environ.get("SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID")
    if not expected_environment:
        raise RuntimeError("SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID must be set by author-golden-solution.ps1 first.")

    client = McpClient()
    try:
        client.request("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "supplier-risk-provisioner", "version": "0.1.0"}})
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        connections_result = call(client, "discover_resources", {"action": "list_connections", "parameters": {"connectorId": CONNECTOR_ID}, "responseMode": "inline"})
        candidates = [
            item for item in connections_result.get("data", {}).get("connections", [])
            if item.get("status") == "Connected" and item.get("connectionReferenceLogicalName") and item.get("connectionId")
        ]
        if len(candidates) != 1:
            raise RuntimeError("Expected exactly one Connected Dataverse connection with a reference in the golden environment.")
        connection = candidates[0]
        connection_key = "dataverse"
        bindings = {
            connection_key: {
                "api": {"name": CONNECTOR_ID},
                "connectionName": connection["connectionId"],
                "connection": {"connectionReferenceLogicalName": connection["connectionReferenceLogicalName"]},
                "runtimeSource": "embedded",
            }
        }
        workflows = [supplier_risk_workflow(connection_key, bindings), procurement_workflow(connection_key, bindings)]

        inventory = call(client, "manage_workflows", {"action": "list", "parameters": {}, "responseMode": "inline"})
        existing_names = {item.get("displayName") for item in inventory.get("data", {}).get("items", [])}
        duplicate_names = [workflow["displayName"] for workflow in workflows if workflow["displayName"] in existing_names]
        if duplicate_names:
            raise RuntimeError("Workflow draft already exists; inspect it before any update: " + ", ".join(duplicate_names))

        validated = []
        for workflow in workflows:
            result = call(client, "manage_workflows", {"action": "validate", "parameters": workflow, "responseMode": "inline"})
            if result.get("status") != "succeeded" or not result.get("data", {}).get("valid", False):
                raise RuntimeError("Workflow validation failed for " + workflow["displayName"] + ": " + json.dumps(result))
            validated.append(workflow["displayName"])

        created = []
        for workflow in workflows:
            result = call(client, "manage_workflows", {"action": "create", "parameters": workflow, "responseMode": "inline"})
            data = result.get("data", {})
            if result.get("status") != "succeeded" or not data.get("persisted") or not data.get("workflowId"):
                raise RuntimeError("Workflow creation outcome is not confirmed for " + workflow["displayName"] + ": " + json.dumps(result))
            created.append({"displayName": workflow["displayName"], "workflowId": data["workflowId"], "revision": data.get("revision"), "editUrl": data.get("editUrl")})

        output = {"environmentId": expected_environment, "connectionReferenceLogicalName": connection["connectionReferenceLogicalName"], "validated": validated, "workflows": created}
        (project_root / "out" / "golden-workflows.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(output, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
