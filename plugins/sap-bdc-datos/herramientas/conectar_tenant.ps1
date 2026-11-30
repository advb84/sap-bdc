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

if ($Alias -eq 'inetum-bdc') {
    Write-Host 'inetum-bdc ya va por el plugin sap-bdc-datos: usa /plugin configure sap-bdc-datos@inetum-sap-bdc.'; exit 1
}
$cfg = Join-Path $Workspace "$Alias\tenant.cmd"
if (-not (Test-Path $cfg)) { Write-Host "No existe $cfg. Da de alta antes el tenant (pídeselo a Claude)."; exit 1 }
$py = Join-Path $env:USERPROFILE '.claude\plugins\data\sap-bdc-datos-inetum-sap-bdc\.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { Write-Host 'Falta el servidor MCP: en Claude Code ejecuta antes /sap-bdc-datos:configurar.'; exit 1 }
$lanzador = Join-Path $PSScriptRoot 'lanzar_mcp.py'
$nombre = "sap-datasphere-$($Alias.ToLower())"

Write-Host ''
Write-Host "Tenant $Alias - credenciales del OAuth Client 'Technical User' (solo lectura)."
Write-Host 'Al escribir no se ve nada: es normal.'
$id = Plano (Read-Host 'Client ID' -AsSecureString)
$sec = Plano (Read-Host 'Client Secret' -AsSecureString)
if (-not $id -or -not $sec) { Write-Host 'Cancelado: Client ID o Secret vacío.'; exit 1 }
Write-DspCredencial $Alias $id $sec
$id = $null; $sec = $null
Write-Host "  [OK] Credencial guardada en Windows ($(Get-DspObjetivo $Alias))."

$conf = Get-Content (Join-Path $env:USERPROFILE '.claude.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$actual = $conf.mcpServers.$nombre
if ($actual -and (($actual.args -join ' ') -like '*lanzar_mcp.py*') -and $actual.command -eq $py) {
    Write-Host "  [OK] $nombre ya estaba registrado."
} else {
    if ($actual) {
        Write-Host "  Ya existe un registro $nombre antiguo (puede tener el secret escrito en .claude.json)."
        $r = Read-Host '  ¿Lo sustituyo? (S/N)'
        if ($r -notmatch '^[sS]') { Write-Host 'Sin cambios en el registro.'; exit 0 }
        & claude mcp remove $nombre -s user | Out-Null
    }
    & claude mcp add $nombre -s user -- $py $lanzador $Alias | Out-Null
    Write-Host "  [OK] $nombre registrado en Claude Code."
}
Write-Host ''
Write-Host "Listo. Abre una sesión NUEVA de Claude Code y pide: 'Ejecuta test_connection de $Alias'."
