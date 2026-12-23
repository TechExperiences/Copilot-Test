# Supplier Risk provisioner

Configuration-driven deployment that first creates a Developer environment through the provisioning service principal and otherwise falls back to a fresh Production environment.

## Safety behavior

- The provisioner first asks the service principal to create a fresh **Developer** environment. No human Power Apps sign-in or personal Developer environment is required.
- If that Developer creation request fails, the provisioner creates a fresh **Production** environment using the existing Production configuration, then deploys the same solution into it.
- `./provision.ps1` is the deployment command and creates cloud resources only after the complete golden solution passes its integrity checks.
- Both agents are published when the golden solution is authored, because their `publish` settings are `true` in configuration. The deployment artifact therefore carries their published versions into each new environment.
- No credential, token, client secret, or personal access token is stored in this project.

## Current command

```powershell
./provision.ps1
```

This command is the non-interactive deployment path. It validates the schema-prerequisite and golden-solution packages, first creates a Developer environment through the service principal, and only falls back to a fresh Production environment if that Developer create request fails. It then assigns the application-user and configured human-admin roles, imports the schema prerequisite, waits until all six Dataverse tables are resolvable, creates a service-principal-owned Dataverse connection, imports the complete solution with its workflow connection references bound to that connection, and loads the 22 Dataverse rows. It does not use MCP, open a browser, or publish the agent.

The imported solution contains two separate, published agents: **Supplier Risk Agent**, with only the Get Supplier Risk Context workflow and its approved SharePoint knowledge source; and **Final Recommendation Agent**, which intentionally contains only its configured instructions. It has no tools, workflows, knowledge sources, connected agents, web search, or memory.

The command deliberately stops before creating an environment if the complete golden solution is absent or incomplete. The small agent-only ZIP already in `artifacts/` is not accepted as a golden solution.

## Required one-time workstation setup

1. Python 3.12 or later.
2. Either an existing `pac auth create` profile authenticated as a Power Platform Admin/System Administrator, or the service-principal configuration below.
3. Copilot Studio authoring access and capacity in the tenant.

The entry script automatically checks for Microsoft Power Platform CLI (`pac`). If it is missing, it installs the official `Microsoft.PowerAppsCLI` WinGet package silently and verifies it before proceeding. It never reinstalls or changes an existing `pac` installation.

On a run, the script authenticates with the configured service principal. Dataverse schema/data deployment uses a client-credentials token scoped to the newly created Dataverse URL; it never logs a token.

## Non-interactive service-principal option

Service-principal mode is enabled in the project configuration. Provide these values in the local `.env` file; when that file exists it takes precedence for a local run. CI should omit `.env` and inject the same environment variables instead. Never place the secret in the JSON file or send it in chat:

```powershell
$env:SUPPLIER_RISK_TENANT_ID = '<tenant-id>'
$env:SUPPLIER_RISK_APPLICATION_ID = '<application-client-id>'
$env:SUPPLIER_RISK_CLIENT_SECRET = '<client-secret>'
$env:SUPPLIER_RISK_ENVIRONMENT_ADMIN_UPN = '<human-admin-upn>'
```

With that mode enabled, the provisioner uses the service principal for Power Platform CLI authentication and a Dataverse client-credentials token; it does not show an interactive sign-in. Immediately after each new environment is created, it creates/uses the application user and assigns the Dataverse **System Administrator** security role. The identity must separately be authorized to create Production environments at the tenant level (normally by a Power Platform Administrator assignment or the organization’s approved equivalent). The Dataverse System Administrator role alone is created only after the environment exists, so it cannot grant tenant-level environment-creation authority.

Each new environment also assigns the UPN from `SUPPLIER_RISK_ENVIRONMENT_ADMIN_UPN` the configured `environmentAdminRole`. This grants the designated human administrator access to the environment in Power Apps, while the service principal continues to perform automation.

After importing and activating the solution workflows, the provisioner uses the Power Automate administration REST API with the service principal to grant that same UPN **CanEdit** co-owner access to every authorable cloud flow in the new environment. This includes imported application-owned flows, so the designated user can publish or test them manually in Copilot Studio. Microsoft dedicated system flows are intentionally excluded. This step uses no Microsoft Graph module, browser sign-in, or tenant Graph consent. A user-created flow or agent is already owned by its creator; this stage addresses imported assets that were created by the solution/application identity.

Use the exact Entra **secret Value** in `.env`, not the Secret ID. The provisioner preserves special characters when calling Power Platform CLI and fails before creating an environment when authentication fails.

## Data model

The manifest is derived from `../Dataverse_Tables` and defines six connected target tables, one standalone **Bid Evaluation Results** table, and four lookup relationships:

```text
RFP Master → RFP Requirement
Supplier Master → Facility Master
Supplier Master → Supplier Risk Assessment
Facility Master → Facility Risk Assessment
```

`Bid Evaluation Results.csv` is schema-only: its custom Dataverse logical column names are preserved, its standard Dataverse system columns are supplied by the platform, and its blank source rows are not created as records. It has no custom relationships and is not referenced by a workflow, agent, tool, or knowledge source.

## One-time golden-solution authoring

MCP is used exactly once per solution version, not per deployment. Its only purpose is to author the real Copilot Studio components that PAC cannot create from raw instructions alone:

1. Run `./author-golden-solution.ps1` from a visible desktop PowerShell window.
2. The script creates a fresh Production authoring environment, assigns both the provisioning service principal and the configured human administrator, deploys the six Dataverse tables, four relationships, and 22 rows, then records the new environment GUID in `.env` as `SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID`.
3. Complete the Microsoft work-account sign-in as the UPN in `SUPPLIER_RISK_ENVIRONMENT_ADMIN_UPN`.
4. The script selects that newly created environment and writes the live MCP authoring schema to `out/copilot-studio-mcp-catalog.json`.
5. Use those live schemas to create the two Dataverse-backed workflows, attach only Get Supplier Risk Context to Supplier Risk Agent, create the standalone Final Recommendation Agent, and place all components in one unmanaged solution.
6. Export that real solution as `artifacts/sra-supplier-risk-golden.zip`, generate its PAC deployment settings as `artifacts/sra-supplier-risk-golden.settings.json`, then run `python ./scripts/seal_golden_solution.py ./config/supplier-risk.production.json`.

The sealing step writes a SHA-256-bound contract. `provision.ps1` checks that contract, the ZIP content, and the PAC settings agree before it will create a target environment.

## Schema-first import

The deployment contains two signed packages:

1. `sra-supplier-risk-schema.zip` contains only the six Dataverse tables and four lookup relationships.
2. `sra-supplier-risk-golden.zip` contains the agents, workflows, connection reference, and the complete solution.

On a fresh environment, Power Platform can take time to expose newly imported table metadata to a Dataverse connector. Importing the workflows before that metadata is available can cause `InvalidOpenApiFlow` / `GetMetadataForGetEntity` errors. The provisioner now imports the schema package first and polls the Dataverse metadata endpoint for every table. It imports the connector-dependent golden package only after that check succeeds. This is automatic within the same `./provision.ps1` command.

## Workflows

The two agent-called workflow specifications are versioned in `workflow-specs/`:

- `get-supplier-risk-context.json` retrieves supplier/facility context and clearly separates approved records from Draft or Reviewed records.
- `get-dataverse-procurement-data.json` retrieves an exact RFP/version and ordered requirement records.

## Connection deployment

The golden solution must contain a Microsoft Dataverse connection reference used by both workflows. On each target deployment, PAC creates a new Dataverse connection owned by the provisioning service principal and writes a target-only PAC settings file under `out/`. The solution import binds every connection reference in the golden settings template to that new connection. No connection ID from the authoring environment is reused.

The Microsoft MCP server is distributed through npm, so `npx` is needed only for one-time golden authoring. The normal deployment path is PowerShell, Python, PAC, and the service principal.
