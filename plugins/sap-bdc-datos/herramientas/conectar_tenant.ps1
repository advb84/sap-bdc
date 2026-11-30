# Conecta Claude Code con un tenant de cliente de SAP Datasphere (consulta de datos por MCP), sin secretos en ficheros.
#   1. Pide el Client ID y el Secret del OAuth Client "Technical User" (no se ven al escribir).
#   2. Los guarda en el Administrador de credenciales de Windows.
#   3. Registra en Claude Code el servidor sap-datasphere-<alias>, que arranca con lanzar_mcp.py.
# Para cambiar el secret, vuelve a ejecutarlo. Lo ejecuta la persona en su terminal: nada pasa por el chat.
# Uso: powershell -ExecutionPolicy Bypass -File conectar_tenant.ps1 <ALIAS> [-Workspace C:\Claude\tenants]
param(
    [Parameter(Mandatory)][string]$Alias,
    [string]$Workspace = 'C:\Claude\tenants'
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\credman.ps1"

function Plano([Security.SecureString]$s) {
    $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
}

if ($Alias -notmatch '^[A-Za-z0-9][A-Za-z0-9-]*$') { throw 'Alias de tenant inválido.' }
if ($Alias -eq 'inetum-bdc') {
    Write-Host 'inetum-bdc ya va por el plugin sap-bdc-datos: usa /plugin configure sap-bdc-datos@inetum-sap-bdc.'; exit 1
}
$cfg = Join-Path $Workspace "$Alias\tenant.cmd"
if (-not (Test-Path $cfg)) { Write-Host "No existe $cfg. Da de alta antes el tenant (pídeselo a Claude)."; exit 1 }
$Workspace = (Resolve-Path -LiteralPath $Workspace).ProviderPath
$py = Join-Path $env:USERPROFILE '.claude\plugins\data\sap-bdc-datos-inetum-sap-bdc\.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { Write-Host 'Falta el servidor MCP: en Claude Code ejecuta antes /sap-bdc-datos:configurar.'; exit 1 }
$lanzador = Join-Path $PSScriptRoot 'lanzar_mcp.py'
$nombre = "sap-datasphere-$($Alias.ToLower())"

$confPath = Join-Path $env:USERPROFILE '.claude.json'
$conf = if (Test-Path -LiteralPath $confPath) {
    Get-Content -LiteralPath $confPath -Raw -Encoding UTF8 | ConvertFrom-Json
}
$actual = $conf.mcpServers.$nombre
$argsActuales = @($actual.args)
$rutaIgual = ($argsActuales.Count -eq 3 -and $argsActuales[2] -eq $Workspace) -or
    ($argsActuales.Count -eq 2 -and $Workspace -eq 'C:\Claude\tenants')
$registroIgual = $actual -and $actual.command -eq $py -and $rutaIgual -and
    $argsActuales[0] -eq $lanzador -and $argsActuales[1] -eq $Alias
if ($actual -and -not $registroIgual) {
    Write-Host "  Ya existe un registro distinto para $nombre."
    $r = Read-Host '  ¿Lo sustituyo? (S/N)'
    if ($r -notmatch '^[sS]$') { Write-Host 'Sin cambios.'; exit 0 }
}

Write-Host ''
Write-Host "Tenant $Alias - credenciales del OAuth Client 'Technical User' (solo lectura)."
Write-Host 'Al escribir no se ve nada: es normal.'
$id = Plano (Read-Host 'Client ID' -AsSecureString)
$sec = Plano (Read-Host 'Client Secret' -AsSecureString)
if (-not $id -or -not $sec) { Write-Host 'Cancelado: Client ID o Secret vacío.'; exit 1 }
Write-DspCredencial $Alias $id $sec
$id = $null; $sec = $null
Write-Host "  [OK] Credencial guardada en Windows ($(Get-DspObjetivo $Alias))."

if ($registroIgual) {
    Write-Host "  [OK] $nombre ya estaba registrado."
} else {
    if ($actual) {
        & claude mcp remove $nombre -s user | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "No se pudo quitar el registro de $nombre." }
    }
    & claude mcp add $nombre -s user -- $py $lanzador $Alias $Workspace | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "No se pudo registrar $nombre." }
    Write-Host "  [OK] $nombre registrado en Claude Code."
}
Write-Host ''
Write-Host "Listo. Abre una sesión NUEVA de Claude Code y pide: 'Ejecuta test_connection de $Alias'."
