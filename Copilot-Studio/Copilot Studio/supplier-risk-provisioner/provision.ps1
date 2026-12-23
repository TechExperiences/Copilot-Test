[CmdletBinding()]
param(
    [string]$Config = "$PSScriptRoot\config\supplier-risk.production.json"
)

$ErrorActionPreference = 'Stop'
# Preserve client-secret characters exactly when passing them to pac.cmd on PowerShell 7+.
if ($PSVersionTable.PSVersion.Major -ge 7) {
    $PSNativeCommandArgumentPassing = 'Standard'
}

function Import-DotEnv([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return }

    foreach ($line in Get-Content -LiteralPath $Path) {
        $trimmedLine = $line.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmedLine) -or $trimmedLine.StartsWith('#')) { continue }
        $match = [regex]::Match($trimmedLine, '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$')
        if (-not $match.Success) {
            throw "Invalid .env entry. Use NAME=value: $trimmedLine"
        }
        $name = $match.Groups[1].Value
        $value = $match.Groups[2].Value.Trim()
        if ($value.Length -ge 2 -and (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'")))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        # A checked local .env is authoritative for this workstation run.
        # CI does not include .env, so it continues to use its injected variables.
        [Environment]::SetEnvironmentVariable($name, $value, 'Process')
    }
}

function Require-Command([string]$Name, [string]$Help) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "$Name is required. $Help"
    }
}

function Test-PowerPlatformCli([string]$Path) {
    $versionOutput = & $Path --version 2>&1
    $versionExitCode = $LASTEXITCODE
    $versionText = ($versionOutput | Out-String)
    if ($versionExitCode -ne 0 -or $versionText -match '(?i)(No Microsoft\.PowerApps\.CLI has been installed|pac install latest|^Error:)') {
        return $false
    }
    return $versionText -match '(?i)Version:'
}

function Install-PowerPlatformCliPayload([string]$Path) {
    Write-Host 'Completing the Power Platform CLI installation...'
    $installOutput = & $Path install latest 2>&1
    $installExitCode = $LASTEXITCODE
    $installText = ($installOutput | Out-String)
    if ($installExitCode -ne 0 -or $installText -match '(?im)(^|\s)(error:|failed|No Microsoft\.PowerApps\.CLI has been installed)') {
        throw "Power Platform CLI payload installation failed. PAC response: $installText"
    }
    if (-not (Test-PowerPlatformCli $Path)) {
        throw 'Power Platform CLI launcher is present but its payload is unavailable. Run "pac install latest" from a visible PowerShell window, then rerun provision.ps1.'
    }
}

function Ensure-PowerPlatformCli {
    $script:PacExecutable = $null
    $pacCommand = Get-Command pac -ErrorAction SilentlyContinue
    if ($pacCommand) {
        $script:PacExecutable = $pacCommand.Source
    }
    if (-not $script:PacExecutable) {
        $standardPacPath = Join-Path $env:LOCALAPPDATA 'Microsoft\PowerAppsCLI\pac.cmd'
        if (Test-Path -LiteralPath $standardPacPath) {
            $script:PacExecutable = $standardPacPath
        }
    }
    if ($script:PacExecutable -and (Test-PowerPlatformCli $script:PacExecutable)) {
        Write-Host "Power Platform CLI found: $script:PacExecutable"
        return
    }
    if ($script:PacExecutable) {
        Install-PowerPlatformCliPayload $script:PacExecutable
        Write-Host "Power Platform CLI ready: $script:PacExecutable"
        return
    }

    $wingetCommand = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $wingetCommand) {
        throw 'Power Platform CLI is missing and WinGet is unavailable. Install Microsoft.PowerAppsCLI, then rerun this command.'
    }

    Write-Host 'Power Platform CLI is missing; installing Microsoft.PowerAppsCLI with WinGet...'
    & winget install --id Microsoft.PowerAppsCLI --exact --source winget --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        throw "Power Platform CLI installation failed with exit code $LASTEXITCODE."
    }

    # WinGet can update PATH only for newly started shells. Re-resolve the command before proceeding.
    $pacCommand = Get-Command pac -ErrorAction SilentlyContinue
    $standardPacPath = Join-Path $env:LOCALAPPDATA 'Microsoft\PowerAppsCLI\pac.cmd'
    if ($pacCommand) { $script:PacExecutable = $pacCommand.Source }
    elseif (Test-Path -LiteralPath $standardPacPath) { $script:PacExecutable = $standardPacPath }
    if (-not $script:PacExecutable) {
        throw 'Power Platform CLI was installed, but pac.exe is not available to this PowerShell session. Restart the shell once and rerun the same command; no project setting or data change is required.'
    }
    if (-not (Test-PowerPlatformCli $script:PacExecutable)) {
        Install-PowerPlatformCliPayload $script:PacExecutable
    }
    Write-Host "Power Platform CLI ready: $script:PacExecutable"
}

function Get-ServicePrincipalSettings($ServicePrincipalConfig) {
    if (-not $ServicePrincipalConfig.enabled) { return $null }

    $tenantId = [Environment]::GetEnvironmentVariable($ServicePrincipalConfig.tenantIdEnvironmentVariable)
    $applicationId = [Environment]::GetEnvironmentVariable($ServicePrincipalConfig.applicationIdEnvironmentVariable)
    $clientSecret = [Environment]::GetEnvironmentVariable($ServicePrincipalConfig.clientSecretEnvironmentVariable)
    foreach ($setting in @(
        @{ Name = $ServicePrincipalConfig.tenantIdEnvironmentVariable; Value = $tenantId },
        @{ Name = $ServicePrincipalConfig.applicationIdEnvironmentVariable; Value = $applicationId },
        @{ Name = $ServicePrincipalConfig.clientSecretEnvironmentVariable; Value = $clientSecret }
    )) {
        if ([string]::IsNullOrWhiteSpace($setting.Value)) {
            throw "Service principal authentication is enabled, but environment variable '$($setting.Name)' is not set."
        }
    }
    foreach ($identifier in @($tenantId, $applicationId)) {
        if ($identifier -notmatch '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$') {
            throw 'Service principal tenant ID and application ID must each be a GUID.'
        }
    }
    return @{ TenantId = $tenantId; ApplicationId = $applicationId; ClientSecret = $clientSecret }
}

function Ensure-PowerPlatformManagementApp($ServicePrincipalSettings) {
    if (-not $ServicePrincipalSettings) {
        throw 'A service principal is required to register the Power Platform management application.'
    }

    $moduleName = 'Microsoft.PowerApps.Administration.PowerShell'
    $module = Get-Module -ListAvailable -Name $moduleName | Sort-Object Version -Descending | Select-Object -First 1
    if (-not $module) {
        Write-Host 'Installing the Power Platform Administration PowerShell module for the current user...'
        Install-Module -Name $moduleName -Scope CurrentUser -Repository PSGallery -Force -AllowClobber -ErrorAction Stop
        $module = Get-Module -ListAvailable -Name $moduleName | Sort-Object Version -Descending | Select-Object -First 1
    }
    if (-not $module) {
        throw 'The Power Platform Administration PowerShell module was not available after installation.'
    }
    Import-Module $module.Path -ErrorAction Stop

    Write-Host 'Authenticating the Power Platform management module with the provisioning service principal...'
    $authOutput = Add-PowerAppsAccount -Endpoint prod -TenantID $ServicePrincipalSettings.TenantId -ApplicationId $ServicePrincipalSettings.ApplicationId -ClientSecret $ServicePrincipalSettings.ClientSecret -UseSystemBrowser $false 2>&1
    $authText = ($authOutput | Out-String).Replace($ServicePrincipalSettings.ClientSecret, '[REDACTED]')
    if ($authText -match '(?im)(^|\s)(error:|failed|AADSTS\d+|authorization)') {
        throw "Power Platform management-module authentication failed. Response: $authText"
    }

    $existing = $null
    try {
        $existing = Get-PowerAppManagementApp -ApplicationId $ServicePrincipalSettings.ApplicationId -ErrorAction Stop
    } catch {
        # A missing registration is the only expected lookup failure. New-PowerAppManagementApp below provides the authoritative result.
        $existing = $null
    }
    if ($existing) {
        Write-Host 'Power Platform management application is already registered.'
        return
    }

    Write-Host 'Registering the provisioning service principal as a Power Platform management application...'
    $registrationOutput = New-PowerAppManagementApp -ApplicationId $ServicePrincipalSettings.ApplicationId 2>&1
    $registrationText = ($registrationOutput | Out-String)
    if ($registrationText -match '(?im)(^|\s)(error:|failed|forbidden|authorization)') {
        throw "Power Platform management-application registration failed. Response: $registrationText"
    }
    Write-Host 'Power Platform management application registration completed.'
}

function Ensure-PacAuthentication([string]$ProfileName, $ServicePrincipalSettings) {
    if ($ServicePrincipalSettings) {
        Write-Host 'Creating a non-interactive Power Platform CLI service-principal profile...'
        # PAC can emit an AADSTS authentication error while returning exit code 0.
        # Capture and validate its response before any environment operation is allowed.
        $authOutput = & $script:PacExecutable auth create --name $ProfileName --applicationId $ServicePrincipalSettings.ApplicationId --clientSecret $ServicePrincipalSettings.ClientSecret --tenant $ServicePrincipalSettings.TenantId 2>&1
        $authExitCode = $LASTEXITCODE
        $authText = ($authOutput | Out-String)
        if ($authExitCode -ne 0 -or $authText -match '(?im)(^|\s)(error:|AADSTS\d+|invalid client|authentication failed)') {
            $entraCode = [regex]::Match($authText, 'AADSTS\d+').Value
            $suffix = if ($entraCode) { " Entra returned $entraCode." } else { '' }
            throw "Power Platform CLI service-principal authentication failed.$suffix Confirm that SUPPLIER_RISK_CLIENT_SECRET contains the new secret Value, not its Secret ID."
        }
        $whoOutput = & $script:PacExecutable auth who 2>&1
        $whoExitCode = $LASTEXITCODE
        $whoText = ($whoOutput | Out-String)
        if ($whoExitCode -ne 0 -or $whoText -match '(?im)(^|\s)(error:|AADSTS\d+|authentication failed)') {
            throw 'Power Platform CLI did not expose a valid service-principal authentication profile.'
        }
        return
    }

    & $script:PacExecutable auth who | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host 'Using the active Power Platform CLI authentication profile.'
        return
    }

    Write-Host "No active Power Platform CLI profile was found. Starting Microsoft sign-in for profile '$ProfileName'..."
    & $script:PacExecutable auth create --name $ProfileName
    if ($LASTEXITCODE -ne 0) {
        throw "Power Platform CLI authentication failed with exit code $LASTEXITCODE."
    }

    & $script:PacExecutable auth who
    if ($LASTEXITCODE -ne 0) {
        throw 'Power Platform CLI did not expose a valid active profile after sign-in.'
    }
}

function Get-DataverseAccessToken([string]$EnvironmentUrl, $ServicePrincipalSettings) {
    if ($ServicePrincipalSettings) {
        try {
            $tokenResponse = Invoke-RestMethod -Method Post -Uri "https://login.microsoftonline.com/$($ServicePrincipalSettings.TenantId)/oauth2/v2.0/token" -ContentType 'application/x-www-form-urlencoded' -Body @{
                client_id = $ServicePrincipalSettings.ApplicationId
                client_secret = $ServicePrincipalSettings.ClientSecret
                scope = "$($EnvironmentUrl.TrimEnd('/'))/.default"
                grant_type = 'client_credentials'
            }
            $token = $tokenResponse.access_token
        } catch {
            throw 'Service principal authentication did not obtain a Dataverse token.'
        }
        if ($token -notmatch '^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$') {
            throw 'Service principal authentication returned an invalid Dataverse token.'
        }
        return $token
    }

    Require-Command az 'Azure CLI is required to obtain a Dataverse-scoped access token.'
    $token = (& az account get-access-token --resource $EnvironmentUrl --query accessToken --output tsv 2>$null | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $token -notmatch '^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$') {
        Write-Host 'Azure CLI sign-in is required to obtain a Dataverse-scoped token.'
        & az login | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Azure CLI authentication failed.' }
        $token = (& az account get-access-token --resource $EnvironmentUrl --query accessToken --output tsv 2>$null | Out-String).Trim()
    }
    if ($token -notmatch '^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$') {
        throw 'Azure CLI did not return a valid Dataverse-scoped access token.'
    }
    return $token
}

function Assign-ProvisioningServicePrincipal([string]$EnvironmentId, $ServicePrincipalSettings, $ServicePrincipalConfig) {
    if (-not $ServicePrincipalSettings) {
        Write-Host 'Service principal assignment is disabled for this run.'
        return
    }

    Write-Host "Assigning Dataverse role '$($ServicePrincipalConfig.dataverseRole)' to the provisioning service principal..."
    & $script:PacExecutable admin assign-user --environment $EnvironmentId --user $ServicePrincipalSettings.ApplicationId --role $ServicePrincipalConfig.dataverseRole --application-user
    if ($LASTEXITCODE -ne 0) {
        throw 'Service principal assignment failed. No Dataverse deployment will begin.'
    }
}

function Assign-EnvironmentAdministrator([string]$EnvironmentId, $EnvironmentConfig) {
    $administratorUpnVariable = $EnvironmentConfig.environmentAdminUpnEnvironmentVariable
    $administratorUpn = [Environment]::GetEnvironmentVariable($administratorUpnVariable)
    if ([string]::IsNullOrWhiteSpace($administratorUpn)) {
        throw "Set '$administratorUpnVariable' in .env so the designated human administrator can access each new environment."
    }
    if ($administratorUpn -notmatch '^[^@\s]+@[^@\s]+\.[^@\s]+$') {
        throw 'environmentAdminUpn must be a valid user principal name.'
    }

    Write-Host "Assigning Dataverse role '$($EnvironmentConfig.environmentAdminRole)' to $administratorUpn..."
    $assignmentOutput = & $script:PacExecutable admin assign-user --environment $EnvironmentId --user $administratorUpn --role $EnvironmentConfig.environmentAdminRole 2>&1
    $assignmentExitCode = $LASTEXITCODE
    $assignmentText = ($assignmentOutput | Out-String)
    if ($assignmentExitCode -ne 0 -or $assignmentText -match '(?im)(^|\s)(error:|does not exist|not found|forbidden|authorization)') {
        throw "Could not assign the configured environment administrator '$administratorUpn'."
    }
}

function Get-ConfiguredEnvironmentAdministratorUpn($EnvironmentConfig) {
    $administratorUpnVariable = $EnvironmentConfig.environmentAdminUpnEnvironmentVariable
    $administratorUpn = [Environment]::GetEnvironmentVariable($administratorUpnVariable)
    if ([string]::IsNullOrWhiteSpace($administratorUpn)) {
        throw "Set '$administratorUpnVariable' in .env so the designated human administrator can access each new environment."
    }
    return $administratorUpn
}

function New-FreshEnvironmentAttempt($EnvironmentConfig, $ServicePrincipalSettings, [string]$EnvironmentType, [string]$NamePrefix, [string]$DomainPrefix) {
    $stamp = Get-Date -Format 'yyyyMMddHHmmss'
    $environmentName = "$NamePrefix-$stamp"
    $domain = "$DomainPrefix$stamp".ToLowerInvariant()

    Write-Host "Creating $EnvironmentType environment: $environmentName"
    $createOutput = & $script:PacExecutable admin create --name $environmentName --type $EnvironmentType --region $EnvironmentConfig.region --currency $EnvironmentConfig.currency --domain $domain --json 2>&1
    $createExitCode = $LASTEXITCODE
    $createText = ($createOutput | Out-String)
    if ($createExitCode -ne 0 -or $createText -match '(?im)(^|\s)(error:|AADSTS\d+|does not have permission|forbidden|authorization)') {
        $safeDetail = $createText.Replace($ServicePrincipalSettings.ClientSecret, '[REDACTED]').Trim()
        if ($safeDetail.Length -gt 1500) { $safeDetail = $safeDetail.Substring(0, 1500) + ' …' }
        if ([string]::IsNullOrWhiteSpace($safeDetail)) { $safeDetail = 'No diagnostic detail was returned by PAC.' }
        return @{ Created = $false; Name = $environmentName; Error = $safeDetail }
    }

    Write-Host "Resolving the new $EnvironmentType environment..."
    $environmentUrl = $null
    $environmentId = $null
    $deadline = (Get-Date).AddMinutes(30)
    do {
        $listed = & $script:PacExecutable admin list --name $environmentName --json
        if ($LASTEXITCODE -eq 0) {
            try {
                $records = $listed | ConvertFrom-Json
                $record = @($records | Where-Object { $_.Environment -eq $environmentName -or $_.DisplayName -eq $environmentName -or $_.Name -eq $environmentName }) | Select-Object -First 1
                if ($record) {
                    $environmentUrl = $record.EnvironmentUrl
                    if (-not $environmentUrl) { $environmentUrl = $record.Url }
                    $environmentId = $record.EnvironmentId
                    if (-not $environmentId) { $environmentId = $record.Id }
                }
            } catch {
                Write-Verbose 'Environment list output was not ready for JSON parsing yet.'
            }
        }
        if (-not $environmentUrl) { Start-Sleep -Seconds 15 }
    } while (-not $environmentUrl -and (Get-Date) -lt $deadline)

    if (-not $environmentUrl -or -not $environmentId) {
        throw "The $EnvironmentType environment was created but its Dataverse URL was not available within 30 minutes. Production fallback was not started because a Developer environment may already exist."
    }
    return @{ Created = $true; Id = $environmentId; Url = $environmentUrl; Name = $environmentName }
}

function Get-GoldenSolution([string]$ConfigurationPath) {
    $verificationOutput = & python "$PSScriptRoot\scripts\verify_golden_solution.py" $ConfigurationPath 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw ($verificationOutput | Out-String).Trim()
    }
    try {
        return ($verificationOutput | Out-String | ConvertFrom-Json)
    } catch {
        throw 'Golden solution verification returned unreadable output.'
    }
}

function Get-SchemaSolution([string]$ConfigurationPath) {
    $verificationOutput = & python "$PSScriptRoot\scripts\verify_schema_solution.py" $ConfigurationPath 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw ($verificationOutput | Out-String).Trim()
    }
    try {
        return ($verificationOutput | Out-String | ConvertFrom-Json)
    } catch {
        throw 'Schema prerequisite solution verification returned unreadable output.'
    }
}

function Import-SchemaSolution([string]$EnvironmentUrl, $SchemaSolution) {
    Write-Host "Importing the Dataverse schema prerequisite into $EnvironmentUrl..."
    $importOutput = & $script:PacExecutable solution import --environment $EnvironmentUrl --path $SchemaSolution.artifactPath --publish-changes --async --max-async-wait-time 60 2>&1
    $importExitCode = $LASTEXITCODE
    $importText = ($importOutput | Out-String)
    if ($importExitCode -ne 0 -or $importText -match '(?im)(^|\s)(error:|failed|forbidden|authorization)') {
        if ([string]::IsNullOrWhiteSpace($importText)) { $importText = 'No diagnostic detail was returned by PAC.' }
        throw "Schema prerequisite import failed. PAC response: $importText"
    }
}

function New-DataverseConnection([string]$EnvironmentUrl, [string]$EnvironmentName, $ServicePrincipalSettings, $SolutionConfig) {
    if (-not $ServicePrincipalSettings) {
        throw 'A service principal is required to create the Dataverse connection non-interactively.'
    }
    $connectionName = "$($SolutionConfig.dataverseConnectionNamePrefix) $EnvironmentName"
    Write-Host "Creating the service-principal Dataverse connection: $connectionName"
    $createOutput = & $script:PacExecutable connection create --environment $EnvironmentUrl --tenant-id $ServicePrincipalSettings.TenantId --name $connectionName --application-id $ServicePrincipalSettings.ApplicationId --client-secret $ServicePrincipalSettings.ClientSecret 2>&1
    $createExitCode = $LASTEXITCODE
    $createText = ($createOutput | Out-String)
    if ($createExitCode -ne 0 -or $createText -match '(?im)(^|\s)(error:|AADSTS\d+|forbidden|authorization|failed)') {
        $safeDetail = $createText.Replace($ServicePrincipalSettings.ClientSecret, '[REDACTED]').Trim()
        if ([string]::IsNullOrWhiteSpace($safeDetail)) { $safeDetail = 'No diagnostic detail was returned by PAC.' }
        throw "Dataverse connection creation failed. PAC response: $safeDetail"
    }

    # PAC 2.17 creates the connection but does not emit its identifier.  Resolve
    # it from the supported connection-list command instead of parsing a
    # human-oriented create response.  The identifier has the documented
    # pac-dv-* form and is what PAC solution import expects in ConnectionId.
    $listedOutput = & $script:PacExecutable connection list --environment $EnvironmentUrl 2>&1
    $listedExitCode = $LASTEXITCODE
    $listedText = ($listedOutput | Out-String)
    if ($listedExitCode -ne 0 -or $listedText -match '(?im)(^|\s)(error:|failed|forbidden|authorization)') {
        throw 'PAC created the Dataverse connection but could not list connections to resolve its identifier. No solution import was attempted.'
    }
    $escapedConnectionName = [regex]::Escape($connectionName)
    $idMatch = [regex]::Match($listedText, "(?m)^\s*(?<id>\S+)\s+$escapedConnectionName\s+(?:/providers/|Connected\s*$)")
    if (-not $idMatch.Success) {
        throw 'PAC created the Dataverse connection but it was not visible in the connection list by its exact name. No solution import was attempted.'
    }
    return $idMatch.Groups['id'].Value
}

function New-TargetSolutionSettings($GoldenSolution, [string]$EnvironmentName, [string]$ConnectionId) {
    $settings = Get-Content -Raw $GoldenSolution.settingsPath | ConvertFrom-Json
    if (-not $settings.ConnectionReferences -or @($settings.ConnectionReferences).Count -lt 1) {
        throw 'Golden solution has no connection references to bind.'
    }
    foreach ($reference in @($settings.ConnectionReferences)) {
        $reference | Add-Member -NotePropertyName ConnectionId -NotePropertyValue $ConnectionId -Force
    }
    $targetPath = Join-Path $PSScriptRoot "out\$EnvironmentName.solution.settings.json"
    $settings | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $targetPath -Encoding utf8
    return $targetPath
}

function Import-GoldenSolution([string]$EnvironmentUrl, $GoldenSolution, [string]$TargetSettingsPath) {
    Write-Host "Importing the complete golden solution into $EnvironmentUrl..."
    # --activate-plugins activates both plug-ins and imported cloud workflows.
    # --publish-changes alone publishes solution customizations but can leave
    # agent-callable workflows inactive in a newly created environment.
    $importOutput = & $script:PacExecutable solution import --environment $EnvironmentUrl --path $GoldenSolution.artifactPath --settings-file $TargetSettingsPath --activate-plugins --publish-changes --async --max-async-wait-time 60 2>&1
    $importExitCode = $LASTEXITCODE
    $importText = ($importOutput | Out-String)
    # The solution package can be imported while Copilot Studio refuses to
    # activate agent-callable flows.  This is a tenant/environment capacity
    # prerequisite, not an import syntax problem. Stop before seed data is
    # loaded so an inactive agent is never presented as a completed deployment.
    if ($importText -match '(?i)(ConsumptionViolation|insufficient Copilot Studio capacity|PaymentRequired)') {
        throw 'Golden solution imported, but Copilot Studio rejected workflow activation because the target environment has insufficient Copilot Studio capacity. Assign eligible Copilot Studio capacity or configure pay-as-you-go for this environment in the Power Platform admin center, then run a new deployment.'
    }
    if ($importExitCode -ne 0 -or $importText -match '(?im)(^|\s)(error:|failed|forbidden|authorization)') {
        if ([string]::IsNullOrWhiteSpace($importText)) { $importText = 'No diagnostic detail was returned by PAC.' }
        throw "Golden solution import failed. PAC response: $importText"
    }
}

Require-Command python 'Install Python 3.12+ before running the provisioner.'
Import-DotEnv (Join-Path $PSScriptRoot '.env')
Ensure-PowerPlatformCli
& python "$PSScriptRoot\scripts\build_manifest.py" $Config
if ($LASTEXITCODE -ne 0) {
    throw "Manifest generation failed with exit code $LASTEXITCODE."
}

$configuration = Get-Content -Raw $Config | ConvertFrom-Json
$manifestPath = Join-Path $PSScriptRoot 'out\deployment-manifest.json'
$manifest = Get-Content -Raw $manifestPath | ConvertFrom-Json
$schemaSolution = Get-SchemaSolution $Config
$goldenSolution = Get-GoldenSolution $Config

Write-Host "`nSupplier Risk provisioner"
Write-Host "Fresh environment per execution: $(-not $configuration.project.environment.reuseExisting)"
Write-Host "Environment strategy: Developer first; $($configuration.project.environment.type) fallback"
$allAgents = @($configuration.agent) + @($configuration.additionalAgents)
Write-Host "Agent publication enabled: $((@($allAgents | Where-Object { $_.publish }).Count) -gt 0)"
Write-Host "Agents in golden solution: $($allAgents.displayName -join ', ')"
Write-Host "Golden solution: $($goldenSolution.solutionUniqueName)"
Write-Host "Schema prerequisite solution: $($schemaSolution.schemaUniqueName)"

$servicePrincipalSettings = Get-ServicePrincipalSettings $configuration.project.servicePrincipal
Ensure-PacAuthentication $configuration.project.authProfileName $servicePrincipalSettings
Ensure-PowerPlatformManagementApp $servicePrincipalSettings

$developerType = if ($configuration.project.environment.developerType) { $configuration.project.environment.developerType } else { 'Developer' }
$developerNamePrefix = if ($configuration.project.environment.developerNamePrefix) { $configuration.project.environment.developerNamePrefix } else { "$($configuration.project.environment.namePrefix)-Dev" }
$developerDomainPrefix = if ($configuration.project.environment.developerDomainPrefix) { $configuration.project.environment.developerDomainPrefix } else { "$($configuration.project.environment.domainPrefix)dev" }
$developerAttempt = New-FreshEnvironmentAttempt $configuration.project.environment $servicePrincipalSettings $developerType $developerNamePrefix $developerDomainPrefix

if ($developerAttempt.Created) {
    $environmentName = $developerAttempt.Name
    $environmentId = $developerAttempt.Id
    $environmentUrl = $developerAttempt.Url
    Write-Host "Developer environment created successfully. Production fallback skipped."
} else {
    Write-Warning "Developer environment creation failed: $($developerAttempt.Error)"
    Write-Host "Falling back to a fresh $($configuration.project.environment.type) environment."
    $productionAttempt = New-FreshEnvironmentAttempt $configuration.project.environment $servicePrincipalSettings $configuration.project.environment.type $configuration.project.environment.namePrefix $configuration.project.environment.domainPrefix
    if (-not $productionAttempt.Created) {
        throw "Developer environment creation failed, and Production fallback creation also failed. Developer: $($developerAttempt.Error) Production: $($productionAttempt.Error)"
    }
    $environmentName = $productionAttempt.Name
    $environmentId = $productionAttempt.Id
    $environmentUrl = $productionAttempt.Url
}

Write-Host "Target Dataverse: $environmentUrl"
Assign-ProvisioningServicePrincipal $environmentId $servicePrincipalSettings $configuration.project.servicePrincipal
Assign-EnvironmentAdministrator $environmentId $configuration.project.environment
$env:DATAVERSE_ACCESS_TOKEN = Get-DataverseAccessToken $environmentUrl $servicePrincipalSettings
Import-SchemaSolution $environmentUrl $schemaSolution
Write-Host 'Waiting for imported Dataverse table metadata before importing workflow connectors...'
& python "$PSScriptRoot\scripts\wait_for_dataverse_schema.py" $Config $environmentUrl
if ($LASTEXITCODE -ne 0) {
    throw "Schema prerequisite did not become ready. The full solution was not imported."
}
$connectionId = New-DataverseConnection $environmentUrl $environmentName $servicePrincipalSettings $configuration.solution
$targetSolutionSettingsPath = New-TargetSolutionSettings $goldenSolution $environmentName $connectionId
Import-GoldenSolution $environmentUrl $goldenSolution $targetSolutionSettingsPath
& python "$PSScriptRoot\scripts\activate_imported_workflows.py" $Config $environmentUrl
if ($LASTEXITCODE -ne 0) {
    throw "Imported workflow activation failed with exit code $LASTEXITCODE. Seed data was not loaded."
}
$configuredAdministratorUpn = Get-ConfiguredEnvironmentAdministratorUpn $configuration.project.environment
Write-Host "Granting editable co-owner access on all authorable workflows to $configuredAdministratorUpn..."
try {
    # This is a PowerShell script, not a native executable.  Do not inspect
    # $LASTEXITCODE here: it can retain an unrelated native-command result.
    & "$PSScriptRoot\scripts\grant_environment_workflow_ownership.ps1" -EnvironmentId $environmentId -EnvironmentUrl $environmentUrl -AdministratorUpn $configuredAdministratorUpn
} catch {
    throw "Workflow ownership assignment failed. Seed data was not loaded. $($_.Exception.Message)"
}
& python "$PSScriptRoot\scripts\deploy_dataverse.py" $manifestPath $environmentUrl
if ($LASTEXITCODE -ne 0) {
    throw "Dataverse schema/data deployment failed with exit code $LASTEXITCODE."
}

Write-Host 'Dataverse schema and data deployment completed successfully.'
Write-Host 'Complete Supplier Risk solution deployed without MCP or browser sign-in.'
