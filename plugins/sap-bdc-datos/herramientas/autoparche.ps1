# Hook de inicio de sesión del plugin sap-bdc-datos: deja el servidor MCP con los parches del equipo.
# Si el entorno del servidor aún no existe, no hace nada. Si ya están aplicados, no dice nada.
# Solo escribe (y Claude lo verá) cuando aplica algo o cuando falla. Nunca bloquea la sesión.
$ErrorActionPreference = 'Continue'
$data = $env:CLAUDE_PLUGIN_DATA
if (-not $data) {
    $raizClaude = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $env:USERPROFILE '.claude' }
    $data = Join-Path $raizClaude 'plugins\data\sap-bdc-datos-sap-bdc'
}
$py = Join-Path $data '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { exit 0 }
$parche = Join-Path $PSScriptRoot 'parche_cli_datasphere.py'
$salida = (& $py $parche 2>&1 | Out-String).Trim()
if ($salida -match 'Parche aplicado') {
    Write-Output "sap-bdc-datos: se han aplicado parches al servidor de datos (MCP). Los servidores de esta sesión ya estaban arrancados: para usarlos con los parches, abre una sesión nueva. Díselo al usuario en una línea."
} elseif ($salida -notmatch 'ya estaba aplicado') {
    Write-Output "sap-bdc-datos: no se han podido aplicar los parches al servidor de datos ($salida). Díselo al usuario y propón /sap-bdc-datos:configurar."
}
exit 0
