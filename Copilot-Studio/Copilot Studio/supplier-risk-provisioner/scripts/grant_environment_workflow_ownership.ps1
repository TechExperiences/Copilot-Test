[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$EnvironmentId,
    [Parameter(Mandatory = $true)][string]$EnvironmentUrl,
    [Parameter(Mandatory = $true)][string]$AdministratorUpn
)

$ErrorActionPreference = 'Stop'

function Get-RequiredEnvironmentVariable([string]$Name) {
    $value = [Environment]::GetEnvironmentVariable($Name)
    if ([string]::IsNullOrWhiteSpace($value)) {
        throw "Required environment variable '$Name' is not set."
    }
    return $value
}

function Get-ClientCredentialsToken([string]$Scope) {
    $tenantId = Get-RequiredEnvironmentVariable 'SUPPLIER_RISK_TENANT_ID'
    $applicationId = Get-RequiredEnvironmentVariable 'SUPPLIER_RISK_APPLICATION_ID'
    $clientSecret = Get-RequiredEnvironmentVariable 'SUPPLIER_RISK_CLIENT_SECRET'
    try {
        $response = Invoke-RestMethod -Method Post -Uri "https://login.microsoftonline.com/$tenantId/oauth2/v2.0/token" -ContentType 'application/x-www-form-urlencoded' -Body @{
            client_id = $applicationId
            client_secret = $clientSecret
            scope = $Scope
            grant_type = 'client_credentials'
        } -TimeoutSec 60
    } catch {
        throw "The provisioning service principal could not obtain a token for $Scope."
    }
    if ([string]::IsNullOrWhiteSpace($response.access_token)) {
        throw "The provisioning service principal did not receive a token for $Scope."
    }
    return $response.access_token
}

function Get-AdministratorPrincipal([string]$Url, [string]$Upn) {
    $token = Get-RequiredEnvironmentVariable 'DATAVERSE_ACCESS_TOKEN'
    $safeUpn = $Upn.Replace("'", "''")
    $filter = [Uri]::EscapeDataString("domainname eq '$safeUpn'")
    $headers = @{ Authorization = "Bearer $token"; Accept = 'application/json' }
    $uri = "$($Url.TrimEnd('/'))/api/data/v9.2/systemusers?`$select=azureactivedirectoryobjectid,domainname,fullname,internalemailaddress&`$filter=$filter"
    $result = Invoke-RestMethod -Method Get -Uri $uri -Headers $headers -TimeoutSec 60
    $users = @($result.value | Where-Object { $_.domainname -ieq $Upn -and -not [string]::IsNullOrWhiteSpace($_.azureactivedirectoryobjectid) })
    if ($users.Count -ne 1) {
        throw "Could not resolve exactly one Dataverse user with an Entra object ID for '$Upn'."
    }
    return $users[0]
}

function Get-AuthorableFlows([string]$Token, [string]$TargetEnvironmentId) {
    $headers = @{ Authorization = "Bearer $Token"; Accept = 'application/json' }
    $uri = "https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/scopes/admin/environments/$TargetEnvironmentId/v2/flows?api-version=2016-11-01&`$top=100"
    $flows = @()
    while ($uri) {
        $response = Invoke-RestMethod -Method Get -Uri $uri -Headers $headers -TimeoutSec 60
        $flows += @($response.value | Where-Object {
            $_.properties.creator.userType -in @('ActiveDirectory', 'ServicePrincipal') -and -not $_.properties.isManaged
        })
        $uri = $response.nextLink
    }
    return $flows
}

function Grant-CanEdit([string]$Token, [string]$TargetEnvironmentId, $Flow, $Principal, [string]$Upn) {
    $headers = @{ Authorization = "Bearer $Token"; Accept = 'application/json'; 'Content-Type' = 'application/json' }
    $displayName = if ($Principal.fullname) { $Principal.fullname } else { $Upn }
    $payload = @{ put = @(@{ properties = @{ principal = @{ email = $Upn; id = $Principal.azureactivedirectoryobjectid; type = 'User'; displayName = $displayName }; roleName = 'CanEdit' } }) } | ConvertTo-Json -Depth 8
    $uri = "https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/scopes/admin/environments/$TargetEnvironmentId/flows/$($Flow.name)/modifyPermissions?api-version=2016-11-01"
    Invoke-RestMethod -Method Post -Uri $uri -Headers $headers -Body $payload -TimeoutSec 60 | Out-Null
}

$principal = Get-AdministratorPrincipal $EnvironmentUrl $AdministratorUpn
$flowToken = Get-ClientCredentialsToken 'https://service.flow.microsoft.com/.default'
$deadline = (Get-Date).AddMinutes(10)
$flows = @()
do {
    try { $flows = @(Get-AuthorableFlows $flowToken $EnvironmentId) } catch { $flows = @() }
    if ($flows.Count -eq 0) { Start-Sleep -Seconds 10 }
} while ($flows.Count -eq 0 -and (Get-Date) -lt $deadline)

if ($flows.Count -eq 0) {
    throw 'No authorable cloud workflows became available for ownership assignment within ten minutes.'
}

foreach ($flow in $flows) {
    Grant-CanEdit $flowToken $EnvironmentId $flow $principal $AdministratorUpn
}

Write-Host "Granted flow co-owner (CanEdit) access to ${AdministratorUpn} for: $($flows.properties.displayName -join ', ')"
