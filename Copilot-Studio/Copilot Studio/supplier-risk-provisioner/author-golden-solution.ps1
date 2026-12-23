[CmdletBinding()]
param(
    [string]$Config = "$PSScriptRoot\config\supplier-risk.production.json"
)

$ErrorActionPreference = 'Stop'

function Import-DotEnv([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return }
    foreach ($line in Get-Content -LiteralPath $Path) {
        $trimmedLine = $line.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmedLine) -or $trimmedLine.StartsWith('#')) { continue }
        $match = [regex]::Match($trimmedLine, '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$')
        if (-not $match.Success) { throw "Invalid .env entry. Use NAME=value: $trimmedLine" }
        $value = $match.Groups[2].Value.Trim()
        if ($value.Length -ge 2 -and (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'")))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        [Environment]::SetEnvironmentVariable($match.Groups[1].Value, $value, 'Process')
    }
}

function Invoke-CopilotMcpTool([string]$ToolName, $Arguments) {
    $argumentsJson = if ($null -eq $Arguments) { '{}' } else { $Arguments | ConvertTo-Json -Compress -Depth 10 }
    $rawResult = & python "$PSScriptRoot\scripts\copilot_mcp_call.py" $ToolName $argumentsJson
    if ($LASTEXITCODE -ne 0) { throw "Copilot Studio MCP tool '$ToolName' failed." }
    try { $result = ($rawResult | Out-String | ConvertFrom-Json) }
    catch { throw "Copilot Studio MCP tool '$ToolName' returned unreadable JSON." }
    if ($result.isError) {
        $message = @($result.content | Where-Object { $_.type -eq 'text' } | ForEach-Object { $_.text }) -join "`n"
        throw "Copilot Studio MCP tool '$ToolName' failed: $message"
    }
    return $result
}

function Get-CopilotMcpStatus {
    $result = Invoke-CopilotMcpTool 'copilot_studio_status' $null
    $statusText = @($result.content | Where-Object { $_.type -eq 'text' } | Select-Object -First 1).text
    try { return $statusText | ConvertFrom-Json }
    catch { throw 'Copilot Studio MCP returned an unreadable connection status.' }
}

function Assert-DefaultHttpsBrowser {
    # The supported Microsoft MCP bridge launches Entra sign-in through Windows'
    # HTTPS protocol handler (rundll32 url.dll,FileProtocolHandler).  A browser
    # executable alone is insufficient when no handler is registered for the user.
    $userChoice = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice' -ErrorAction SilentlyContinue
    if ($userChoice -and -not [string]::IsNullOrWhiteSpace($userChoice.ProgId)) { return }
    try { Start-Process 'ms-settings:defaultapps' } catch { }
    throw 'Windows has no default browser registered for HTTPS. The Default apps settings page was opened: select Microsoft Edge or Google Chrome and choose Set default, then rerun author-golden-solution.ps1. This is required by the Microsoft MCP bridge and cannot be safely set by the project script.'
}

function Test-PowerPlatformCli([string]$Path) {
    $versionOutput = & $Path --version 2>&1
    $versionExitCode = $LASTEXITCODE
    $versionText = ($versionOutput | Out-String)
    if ($versionExitCode -ne 0 -or $versionText -match '(?i)(No Microsoft\.PowerApps\.CLI has been installed|pac install latest|^Error:)') { return $false }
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
        throw 'Power Platform CLI launcher is present but its payload is unavailable. Run "pac install latest" from a visible PowerShell window, then rerun author-golden-solution.ps1.'
    }
}

function Ensure-PowerPlatformCli {
    $script:PacExecutable = $null
    $pacCommand = Get-Command pac -ErrorAction SilentlyContinue
    if ($pacCommand) { $script:PacExecutable = $pacCommand.Source }
    if (-not $script:PacExecutable) {
        $standardPacPath = Join-Path $env:LOCALAPPDATA 'Microsoft\PowerAppsCLI\pac.cmd'
        if (Test-Path -LiteralPath $standardPacPath) { $script:PacExecutable = $standardPacPath }
    }
    if ($script:PacExecutable -and (Test-PowerPlatformCli $script:PacExecutable)) { Write-Host "Power Platform CLI found: $script:PacExecutable"; return }
    if ($script:PacExecutable) { Install-PowerPlatformCliPayload $script:PacExecutable; Write-Host "Power Platform CLI ready: $script:PacExecutable"; return }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw 'Power Platform CLI is missing and WinGet is unavailable. Install Microsoft.PowerAppsCLI, then rerun this command.'
    }
    Write-Host 'Power Platform CLI is missing; installing Microsoft.PowerAppsCLI with WinGet...'
    & winget install --id Microsoft.PowerAppsCLI --exact --source winget --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "Power Platform CLI installation failed with exit code $LASTEXITCODE." }
    $standardPacPath = Join-Path $env:LOCALAPPDATA 'Microsoft\PowerAppsCLI\pac.cmd'
    if (Test-Path -LiteralPath $standardPacPath) { $script:PacExecutable = $standardPacPath }
    if (-not $script:PacExecutable) { throw 'Power Platform CLI was installed but is not available to this PowerShell session. Restart once and rerun this command.' }
    if (-not (Test-PowerPlatformCli $script:PacExecutable)) { Install-PowerPlatformCliPayload $script:PacExecutable }
    Write-Host "Power Platform CLI ready: $script:PacExecutable"
}

function Get-ServicePrincipalSettings($ServicePrincipalConfig) {
    $tenantId = [Environment]::GetEnvironmentVariable($ServicePrincipalConfig.tenantIdEnvironmentVariable)
    $applicationId = [Environment]::GetEnvironmentVariable($ServicePrincipalConfig.applicationIdEnvironmentVariable)
    $clientSecret = [Environment]::GetEnvironmentVariable($ServicePrincipalConfig.clientSecretEnvironmentVariable)
    foreach ($setting in @($tenantId, $applicationId, $clientSecret)) {
        if ([string]::IsNullOrWhiteSpace($setting)) { throw 'Set the service-principal tenant ID, application ID, and secret in .env before authoring.' }
    }
    return @{ TenantId = $tenantId; ApplicationId = $applicationId; ClientSecret = $clientSecret }
}

function Ensure-PacAuthentication($ServicePrincipalSettings, [string]$ProfileName) {
    Write-Host 'Creating a non-interactive Power Platform CLI service-principal profile...'
    $result = & $script:PacExecutable auth create --name $ProfileName --applicationId $ServicePrincipalSettings.ApplicationId --clientSecret $ServicePrincipalSettings.ClientSecret --tenant $ServicePrincipalSettings.TenantId 2>&1
    $text = ($result | Out-String)
    if ($LASTEXITCODE -ne 0 -or $text -match '(?im)(^|\s)(error:|AADSTS\d+|invalid client|authentication failed)') {
        throw 'Power Platform CLI service-principal authentication failed. Check that .env contains the current client-secret Value, not the Secret ID.'
    }
}

function Get-DataverseAccessToken([string]$EnvironmentUrl, $ServicePrincipalSettings) {
    try {
        $response = Invoke-RestMethod -Method Post -Uri "https://login.microsoftonline.com/$($ServicePrincipalSettings.TenantId)/oauth2/v2.0/token" -ContentType 'application/x-www-form-urlencoded' -Body @{
            client_id = $ServicePrincipalSettings.ApplicationId
            client_secret = $ServicePrincipalSettings.ClientSecret
            scope = "$($EnvironmentUrl.TrimEnd('/'))/.default"
            grant_type = 'client_credentials'
        }
        return $response.access_token
    } catch { throw 'Could not obtain a Dataverse token for the new golden authoring environment.' }
}

function Assign-DataverseRole([string]$EnvironmentId, [string]$User, [string]$Role, [bool]$ApplicationUser) {
    $arguments = @('admin', 'assign-user', '--environment', $EnvironmentId, '--user', $User, '--role', $Role)
    if ($ApplicationUser) { $arguments += '--application-user' }
    & $script:PacExecutable @arguments
    if ($LASTEXITCODE -ne 0) { throw "Could not assign Dataverse role '$Role' to '$User'." }
}

function Set-DotEnvValue([string]$Path, [string]$Name, [string]$Value) {
    $lines = if (Test-Path -LiteralPath $Path) { @(Get-Content -LiteralPath $Path) } else { @() }
    $replaced = $false
    $updated = foreach ($line in $lines) {
        if ($line -match "^$([regex]::Escape($Name))=") {
            $replaced = $true
            "$Name=$Value"
        } else { $line }
    }
    if (-not $replaced) { $updated += "$Name=$Value" }
    Set-Content -LiteralPath $Path -Value $updated -Encoding utf8
    [Environment]::SetEnvironmentVariable($Name, $Value, 'Process')
}

function New-GoldenAuthoringEnvironment($Configuration, $ServicePrincipalSettings, [string]$ManifestPath) {
    $environmentConfig = $Configuration.project.environment
    $stamp = Get-Date -Format 'yyyyMMddHHmmss'
    $environmentName = "$($environmentConfig.namePrefix)-Author-$stamp"
    # Dataverse domains are limited to 32 characters; this stays under that limit.
    $domain = "sraauthor$stamp"
    Write-Host "Creating fresh golden authoring environment: $environmentName"
    $createOutput = & $script:PacExecutable admin create --name $environmentName --type $environmentConfig.type --region $environmentConfig.region --currency $environmentConfig.currency --domain $domain --json 2>&1
    $createText = ($createOutput | Out-String)
    if ($LASTEXITCODE -ne 0 -or $createText -match '(?im)(^|\s)(error:|AADSTS\d+|forbidden|authorization)') {
        throw "Golden authoring environment creation failed. PAC response: $createText"
    }

    $environmentId = $null
    $environmentUrl = $null
    $deadline = (Get-Date).AddMinutes(30)
    do {
        $listed = & $script:PacExecutable admin list --name $environmentName --json
        if ($LASTEXITCODE -eq 0) {
            try {
                $record = @($listed | ConvertFrom-Json | Where-Object { $_.DisplayName -eq $environmentName -or $_.Environment -eq $environmentName -or $_.Name -eq $environmentName }) | Select-Object -First 1
                if ($record) {
                    $environmentId = if ($record.EnvironmentId) { $record.EnvironmentId } else { $record.Id }
                    $environmentUrl = if ($record.EnvironmentUrl) { $record.EnvironmentUrl } else { $record.Url }
                }
            } catch { Write-Verbose 'Environment is not ready for lookup yet.' }
        }
        if (-not $environmentId -or -not $environmentUrl) { Start-Sleep -Seconds 15 }
    } while ((-not $environmentId -or -not $environmentUrl) -and (Get-Date) -lt $deadline)
    if (-not $environmentId -or -not $environmentUrl) { throw 'Golden authoring environment was created but did not become available within 30 minutes.' }

    # Persist immediately: a recoverable schema/data failure must resume this environment,
    # not create another Production authoring environment on the next run.
    Set-DotEnvValue (Join-Path $PSScriptRoot '.env') 'SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID' $environmentId
    Set-DotEnvValue (Join-Path $PSScriptRoot '.env') 'SUPPLIER_RISK_GOLDEN_ENVIRONMENT_URL' $environmentUrl
    Write-Host "Golden authoring environment ID recorded in .env: $environmentId"

    Write-Host 'Assigning System Administrator to the provisioning service principal...'
    Assign-DataverseRole $environmentId $ServicePrincipalSettings.ApplicationId $Configuration.project.servicePrincipal.dataverseRole $true
    $adminUpn = [Environment]::GetEnvironmentVariable($environmentConfig.environmentAdminUpnEnvironmentVariable)
    Write-Host "Assigning System Administrator to $adminUpn..."
    Assign-DataverseRole $environmentId $adminUpn $environmentConfig.environmentAdminRole $false
    $env:DATAVERSE_ACCESS_TOKEN = Get-DataverseAccessToken $environmentUrl $ServicePrincipalSettings
    & python "$PSScriptRoot\scripts\deploy_dataverse.py" $ManifestPath $environmentUrl
    if ($LASTEXITCODE -ne 0) { throw 'Dataverse schema/data deployment failed for the golden authoring environment.' }
    return @{ Id = $environmentId; Url = $environmentUrl; Name = $environmentName }
}

function Resume-GoldenAuthoringEnvironment([string]$EnvironmentId, [string]$EnvironmentUrl, $Configuration, $ServicePrincipalSettings, [string]$ManifestPath) {
    if ($EnvironmentUrl -notmatch '^https://[^/]+\.crm\.dynamics\.com/?$') {
        throw 'SUPPLIER_RISK_GOLDEN_ENVIRONMENT_URL in .env must be the Dataverse URL recorded by the authoring bootstrap.'
    }
    $environmentName = 'saved golden authoring environment'

    Write-Host "Resuming golden authoring environment: $environmentName"
    Assign-DataverseRole $EnvironmentId $ServicePrincipalSettings.ApplicationId $Configuration.project.servicePrincipal.dataverseRole $true
    $adminUpn = [Environment]::GetEnvironmentVariable($Configuration.project.environment.environmentAdminUpnEnvironmentVariable)
    Assign-DataverseRole $EnvironmentId $adminUpn $Configuration.project.environment.environmentAdminRole $false
    $env:DATAVERSE_ACCESS_TOKEN = Get-DataverseAccessToken $environmentUrl $ServicePrincipalSettings
    & python "$PSScriptRoot\scripts\deploy_dataverse.py" $ManifestPath $environmentUrl
    if ($LASTEXITCODE -ne 0) { throw 'Dataverse schema/data deployment could not be resumed for the golden authoring environment.' }
    return @{ Id = $EnvironmentId; Url = $environmentUrl; Name = $environmentName }
}

function Test-GoldenAuthoringEnvironmentExists([string]$EnvironmentId) {
    $listed = & $script:PacExecutable admin list --json 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not verify whether the saved golden authoring environment still exists.'
    }
    try {
        return @($listed | ConvertFrom-Json | Where-Object {
            $_.EnvironmentId -eq $EnvironmentId -or $_.Id -eq $EnvironmentId
        }).Count -gt 0
    } catch {
        throw 'Power Platform CLI returned unreadable environment inventory while checking the saved golden authoring environment.'
    }
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Install Python 3.12+ before authoring the golden solution.' }
Import-DotEnv (Join-Path $PSScriptRoot '.env')
$configuration = Get-Content -Raw $Config | ConvertFrom-Json
$expectedUpn = [Environment]::GetEnvironmentVariable($configuration.project.environment.environmentAdminUpnEnvironmentVariable)
$environmentId = [Environment]::GetEnvironmentVariable('SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID')
$environmentUrl = [Environment]::GetEnvironmentVariable('SUPPLIER_RISK_GOLDEN_ENVIRONMENT_URL')

if ([string]::IsNullOrWhiteSpace($expectedUpn)) {
    throw "Set '$($configuration.project.environment.environmentAdminUpnEnvironmentVariable)' in .env before authoring."
}
Ensure-PowerPlatformCli
$manifestPath = Join-Path $PSScriptRoot 'out\deployment-manifest.json'
& python "$PSScriptRoot\scripts\build_manifest.py" $Config
if ($LASTEXITCODE -ne 0) { throw 'Manifest generation failed for golden authoring.' }
$servicePrincipalSettings = Get-ServicePrincipalSettings $configuration.project.servicePrincipal
Ensure-PacAuthentication $servicePrincipalSettings $configuration.project.authProfileName

if (-not [string]::IsNullOrWhiteSpace($environmentId) -and -not (Test-GoldenAuthoringEnvironmentExists $environmentId)) {
    Write-Warning 'The saved golden authoring environment no longer exists. Creating a replacement golden authoring environment.'
    Set-DotEnvValue (Join-Path $PSScriptRoot '.env') 'SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID' ''
    Set-DotEnvValue (Join-Path $PSScriptRoot '.env') 'SUPPLIER_RISK_GOLDEN_ENVIRONMENT_URL' ''
    $environmentId = $null
    $environmentUrl = $null
}

if ([string]::IsNullOrWhiteSpace($environmentId)) {
    $goldenEnvironment = New-GoldenAuthoringEnvironment $configuration $servicePrincipalSettings $manifestPath
    $environmentId = $goldenEnvironment.Id
    Write-Host "Golden authoring environment ready: $($goldenEnvironment.Name) ($environmentId)"
} elseif ($environmentId -notmatch '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$') {
    throw 'SUPPLIER_RISK_GOLDEN_ENVIRONMENT_ID in .env must be an environment GUID.'
} else {
    $goldenEnvironment = Resume-GoldenAuthoringEnvironment $environmentId $environmentUrl $configuration $servicePrincipalSettings $manifestPath
}

$status = Get-CopilotMcpStatus
if (-not $status.signedIn) {
    Assert-DefaultHttpsBrowser
    Write-Host 'Opening the one-time Copilot Studio work-account sign-in...'
    Invoke-CopilotMcpTool 'copilot_studio_connect' $null | Out-Null
    $status = Get-CopilotMcpStatus
}
if (-not $status.signedIn) {
    throw 'Copilot Studio sign-in is incomplete. Complete the browser prompt using the configured work account, then rerun this exact command.'
}

$accountText = $status.account | ConvertTo-Json -Compress
if ($accountText -notmatch [regex]::Escape($expectedUpn)) {
    throw "Copilot Studio is signed in as a different account. Sign in as '$expectedUpn', then rerun this command."
}

Write-Host "Selecting golden authoring environment: $environmentId"
Invoke-CopilotMcpTool 'copilot_studio_select_environment' @{ environment = $environmentId } | Out-Null
& python "$PSScriptRoot\scripts\discover_copilot_mcp.py" "$PSScriptRoot\out\copilot-studio-mcp-catalog.json"
if ($LASTEXITCODE -ne 0) { throw 'Copilot Studio authoring schema discovery failed.' }

Write-Host 'Copilot Studio is ready for one-time golden-solution authoring.'
Write-Host 'The authoring environment and its Dataverse schema/data are real. The agent, workflows, and solution are created next using the discovered live MCP schemas.'
