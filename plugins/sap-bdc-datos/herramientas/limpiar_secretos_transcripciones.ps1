# Sustituye por *** los client secrets de los MCP de Datasphere que hayan quedado en las transcripciones de Claude Code.
# Toma los secretos del Administrador de credenciales (tenants de cliente) y de registros antiguos en ~/.claude.json.
# No los imprime. Los del plugin sap-bdc-datos los guarda Claude Code y no se pueden leer desde aquí.
# Ejecutar con la sesión afectada CERRADA.
# Uso: powershell -ExecutionPolicy Bypass -File limpiar_secretos_transcripciones.ps1 [-Proyecto C--Claude-tenants] [-Excluir <id-sesion>]
param([string]$Proyecto = 'C--Claude-tenants', [string]$Excluir = '')
. "$PSScriptRoot\credman.ps1"

$secretos = @(Get-DspSecretos)
$cfg = Get-Content "$env:USERPROFILE\.claude.json" -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($p in $cfg.mcpServers.PSObject.Properties) {
    $s = $p.Value.env.DATASPHERE_CLIENT_SECRET
    if ($s) { $secretos += $s }
}
$secretos = @($secretos | Where-Object { $_ } | Sort-Object -Unique)
if (-not $secretos) { Write-Output 'No hay secretos que buscar.'; exit 1 }

$dir = "$env:USERPROFILE\.claude\projects\$Proyecto"
$n = 0
foreach ($f in Get-ChildItem $dir -Filter *.jsonl) {
    if ($Excluir -and $f.BaseName -eq $Excluir) { continue }
    $txt = [System.IO.File]::ReadAllText($f.FullName)
    $orig = $txt
    foreach ($s in $secretos) {
        foreach ($v in @($s, ($s -replace '\$', '\\$'))) { $txt = $txt.Replace($v, '***') }
    }
    if ($txt -ne $orig) {
        [System.IO.File]::WriteAllText($f.FullName, $txt, (New-Object System.Text.UTF8Encoding($false)))
        Write-Output "Limpio: $($f.Name)"; $n++
    }
}
Write-Output "Transcripciones limpiadas: $n"
