param(
    [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9-]{0,39}$')][string]$Alias,
    [Parameter(Mandatory)][string]$SacHost,
    [Parameter(Mandatory)][string]$TokenUrl,
    [switch]$Servidor,
    [switch]$HabilitarCopia,
    [switch]$SoloCredenciales
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\credman.ps1"

foreach ($address in @($SacHost, $TokenUrl)) {
    if ($address -notmatch '^https://[^\s\\]+$') { throw 'Usa URLs HTTPS.' }
    $uri = [uri]$address
    if (-not $uri.IsAbsoluteUri -or -not $uri.Host -or $uri.UserInfo -or $uri.Query -or $uri.Fragment) {
        throw 'Usa URLs HTTPS sin credenciales, consulta ni fragmento.'
    }
}
if (([uri]$SacHost).AbsolutePath -ne '/') { throw 'Indica solo el origen HTTPS de SAC.' }

$name = "sap-sac-$($Alias.ToLowerInvariant())"
if ($HabilitarCopia) { $name += "-copia" }
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $key = [BitConverter]::ToString($sha.ComputeHash(
        [Text.Encoding]::UTF8.GetBytes("$($SacHost.TrimEnd('/'))|${TokenUrl}")
    )).Replace('-', '')
} finally { $sha.Dispose() }
$target = "${name}:$key"
$root = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $env:USERPROFILE '.claude' }
$venv = Join-Path $root 'plugins\data\sap-bdc-datos-sap-bdc\sac-venv'
$py = Join-Path $venv 'Scripts\python.exe'
$serverScript = Join-Path $PSScriptRoot 'sac_mcp.py'

if ($Servidor) {
    $credential = [CredManDsp]::Read($target)
    if (-not $credential) { throw 'Falta la credencial SAC para este alias y host.' }
    $env:SAC_HOST = $SacHost
    $env:SAC_TOKEN_URL = $TokenUrl
    $env:SAC_CLIENT_ID = $credential[0]
    $env:SAC_CLIENT_SECRET = $credential[1]
    $env:SAC_HABILITAR_COPIA = if ($HabilitarCopia) { "1" } else { "0" }
    try {
        & $py $serverScript
        exit $LASTEXITCODE
    } finally {
        Remove-Item Env:SAC_CLIENT_SECRET, Env:SAC_CLIENT_ID -ErrorAction SilentlyContinue
    }
}

function Read-Secret([string]$Label) {
    $secure = Read-Host $Label -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
}

if (-not $SoloCredenciales) {
    $null = Get-Command claude
    if (-not (Test-Path -LiteralPath $py)) {
        & python -m venv $venv
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno SAC.' }
    }
    & $py -m pip install --disable-pip-version-check -r (Join-Path $PSScriptRoot 'requirements-sac.txt')
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar el SDK MCP de SAC.' }
}
$clientId = Read-Secret 'Client ID SAC'
$secret = Read-Secret 'Client Secret SAC'
if (-not $clientId -or -not $secret) { throw 'Client ID o Client Secret vacío.' }
[CredManDsp]::Write($target, $clientId, $secret)
$secret = $null
$clientId = $null

if (-not $SoloCredenciales) {
    $opciones = if ($HabilitarCopia) { @('-HabilitarCopia') } else { @() }
    & claude mcp add --transport stdio --scope user $name -- powershell.exe -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath -Servidor -Alias $Alias -SacHost $SacHost -TokenUrl $TokenUrl @opciones
    if ($LASTEXITCODE -ne 0) { throw "No se pudo registrar $name. Si ya existe, comprueba su configuración con claude mcp get." }
}
Write-Host "Credencial SAC guardada para $name. Abre otra sesión y comprueba el conector en /mcp."
