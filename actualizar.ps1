[CmdletBinding()]
param(
    [ValidatePattern('^v?\d+\.\d+\.\d+(?:-rc\.\d+)?$')][string]$Version,
    [switch]$Instalar,
    [switch]$PermitirRetroceso,
    [string]$Archivo,
    [ValidatePattern('^[0-9a-fA-F]{64}$')][string]$Sha256,
    [string]$Destino = 'C:\Claude\plugins\inetum-sap-bdc'
)

$ErrorActionPreference = 'Stop'
$repositorio = 'https://api.github.com/repos/advb84/sap-bdc'

function Leer-Manifiesto([string]$Ruta) {
    Get-Content -LiteralPath $Ruta -Raw -Encoding UTF8 | ConvertFrom-Json
}

function Orden-Version([string]$Nombre) {
    if ($Nombre -notmatch '^(\d+\.\d+\.\d+)(?:-rc\.(\d+))?$') {
        throw "Version no reconocida: $Nombre"
    }
    $base = [version]$Matches[1]
    $revision = if ($Matches[2]) { [int]$Matches[2] } else { [int]::MaxValue }
    [version]::new($base.Major, $base.Minor, $base.Build, $revision)
}

function Cabeceras-GitHub {
    $antesGit = $env:GIT_TERMINAL_PROMPT
    $antesGcm = $env:GCM_INTERACTIVE
    try {
        $env:GIT_TERMINAL_PROMPT = '0'
        $env:GCM_INTERACTIVE = 'Never'
        $respuesta = "protocol=https`nhost=github.com`npath=advb84/sap-bdc.git`n`n" | git credential fill
        $secreto = @($respuesta | Where-Object { $_ -like 'password=*' })
        if ($LASTEXITCODE -ne 0 -or $secreto.Count -ne 1) {
            throw 'Inicia sesion en GitHub con Git para acceder al repositorio privado.'
        }
        @{ Authorization = 'Bearer ' + $secreto[0].Substring(9)
           Accept = 'application/vnd.github+json'; 'User-Agent' = 'Inetum-SAP-BDC' }
    } finally {
        $env:GIT_TERMINAL_PROMPT = $antesGit
        $env:GCM_INTERACTIVE = $antesGcm
    }
}

function Obtener-Release($Cabeceras, [string]$VersionSolicitada) {
    $ruta = if ($VersionSolicitada) { "tags/v$VersionSolicitada" } else { 'latest' }
    try {
        $release = Invoke-RestMethod -Uri "$repositorio/releases/$ruta" -Headers $Cabeceras -TimeoutSec 30
    } catch {
        if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404) {
            throw 'No hay una publicacion para ese canal o version, o la cuenta no tiene acceso. Para una candidata indica -Version.'
        }
        throw
    }
    $numero = ([string]$release.tag_name).TrimStart('v')
    [void](Orden-Version $numero)
    if ($release.draft -or (-not $VersionSolicitada -and $release.prerelease) -or
        ($VersionSolicitada -and $numero -ne $VersionSolicitada)) {
        throw 'La publicacion no corresponde al canal solicitado.'
    }

    $nombre = "inetum-sap-bdc-$numero.zip"
    $archivos = @($release.assets | Where-Object { $_.name -eq $nombre -and $_.state -eq 'uploaded' })
    if ($archivos.Count -ne 1 -or $archivos[0].digest -notmatch '^sha256:[0-9a-fA-F]{64}$') {
        throw 'La publicacion no tiene un ZIP unico con SHA-256 verificable.'
    }
    @{ Numero = $numero; Archivo = $archivos[0] }
}

function Descargar-Zip($Recurso, $Cabeceras, [string]$Salida) {
    Add-Type -AssemblyName System.Net.Http
    $handler = [Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect = $false
    $cliente = [Net.Http.HttpClient]::new($handler)
    $cliente.Timeout = [TimeSpan]::FromMinutes(3)
    $consulta = [Net.Http.HttpRequestMessage]::new('GET', "$repositorio/releases/assets/$([long]$Recurso.id)")
    $consulta.Headers.Add('Authorization', $Cabeceras.Authorization)
    $consulta.Headers.Add('User-Agent', 'Inetum-SAP-BDC')
    $consulta.Headers.Add('Accept', 'application/octet-stream')
    $respuesta = $null
    try {
        $respuesta = $cliente.SendAsync($consulta, [Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
        if ([int]$respuesta.StatusCode -eq 302) {
            $uri = $respuesta.Headers.Location
            if ($null -eq $uri -or -not $uri.IsAbsoluteUri -or $uri.Scheme -ne 'https' -or
                $uri.Host -notlike '*.githubusercontent.com') {
                throw 'GitHub devolvio un destino de descarga inesperado.'
            }
            $respuesta.Dispose()
            # La descarga firmada no recibe los encabezados de autenticacion de la API.
            $respuesta = $cliente.GetAsync($uri, [Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
        }
        [void]$respuesta.EnsureSuccessStatusCode()
        $flujo = [IO.File]::Open($Salida, [IO.FileMode]::CreateNew)
        try { [void]$respuesta.Content.CopyToAsync($flujo).GetAwaiter().GetResult() }
        finally { $flujo.Dispose() }
    } finally {
        if ($null -ne $respuesta) { $respuesta.Dispose() }
        $consulta.Dispose()
        $cliente.Dispose()
    }
}

function Plugin-Registrado([string]$Nombre = 'sap-bdc') {
    $lista = & claude plugin list --json
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar Claude Code.' }
    $lista | ConvertFrom-Json | Where-Object { $_.id -eq "$Nombre@inetum-sap-bdc" -and $_.scope -eq 'user' }
}

function Verificar-Destino([string]$Ruta) {
    $lista = & claude plugin marketplace list --json
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar el marketplace de Claude Code.' }
    $registro = $lista | ConvertFrom-Json | Where-Object name -eq 'inetum-sap-bdc'
    if ($registro -and ($registro.source -ne 'directory' -or
                        [IO.Path]::GetFullPath($registro.installLocation).TrimEnd([char]92) -ne $Ruta.TrimEnd([char]92))) {
        throw 'El destino no coincide con el marketplace local registrado en Claude Code.'
    }
}

if ($PermitirRetroceso -and (-not $Instalar -or -not $Version)) {
    throw 'Para volver a una version, usa -Instalar -Version <numero> -PermitirRetroceso.'
}
if ([bool]$Archivo -ne [bool]$Sha256 -or ($Archivo -and -not $Version)) {
    throw 'Un ZIP local requiere -Archivo, -Sha256 y -Version.'
}
$solicitada = ([string]$Version).TrimStart('v')
$destinoCompleto = [IO.Path]::GetFullPath($Destino)
$manifestActual = Join-Path $destinoCompleto 'plugins/sap-bdc/.claude-plugin/plugin.json'
$actual = if (Test-Path -LiteralPath $manifestActual) { (Leer-Manifiesto $manifestActual).version } else { $null }
if ($Archivo) {
    $numero = $solicitada
    $origenLocal = (Resolve-Path -LiteralPath $Archivo).Path
    $digest = $Sha256
} else {
    $credencial = Cabeceras-GitHub
    $encontrada = Obtener-Release $credencial $solicitada
    $numero = $encontrada.Numero
    $digest = $encontrada.Archivo.digest.Substring(7)
}
Write-Host "Version del marketplace local: $actual | Publicacion elegida: $numero"
if (-not $Instalar) { return }
Verificar-Destino $destinoCompleto
$registrado = Plugin-Registrado
$datosAnteriores = Plugin-Registrado 'sap-bdc-datos'
$rutaDatos = 'plugins/sap-bdc-datos/.claude-plugin/plugin.json'
$datosLocales = Join-Path $destinoCompleto $rutaDatos
if ($actual -eq $numero -and $registrado.version -eq $numero -and
    (-not $datosAnteriores -or ((Test-Path -LiteralPath $datosLocales) -and
      $datosAnteriores.version -eq (Leer-Manifiesto $datosLocales).version))) {
    Write-Host 'Ya esta en esa version.'
    return
}
if ($actual -and (Orden-Version $actual) -gt (Orden-Version $numero) -and -not $PermitirRetroceso) {
    throw 'La version elegida es anterior. Usa -PermitirRetroceso con una version explicita si quieres restaurarla.'
}
if ($destinoCompleto -match '["%!\r\n]') { throw 'El destino contiene caracteres no admitidos por instalar.cmd.' }
$catalogo = Join-Path $destinoCompleto '.claude-plugin/marketplace.json'
if ((Test-Path -LiteralPath $catalogo) -and (Leer-Manifiesto $catalogo).name -ne 'inetum-sap-bdc') {
    throw 'La carpeta pertenece a otro marketplace.'
}

$temporal = Join-Path ([IO.Path]::GetTempPath()) ('sap-bdc-actualizar-' + [guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $temporal)
$zip = Join-Path $temporal 'paquete.zip'
if ($Archivo) { Copy-Item -LiteralPath $origenLocal -Destination $zip }
else { Descargar-Zip $encontrada.Archivo $credencial $zip }
$credencial = $null
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ine $digest) {
    throw 'El SHA-256 no coincide. La instalacion queda intacta.'
}
$paquete = Join-Path $temporal 'paquete'
Expand-Archive -LiteralPath $zip -DestinationPath $paquete
$manifest = Leer-Manifiesto (Join-Path $paquete 'plugins/sap-bdc/.claude-plugin/plugin.json')
$marketplace = Leer-Manifiesto (Join-Path $paquete '.claude-plugin/marketplace.json')
$instalador = Join-Path $paquete 'instalar.cmd'
if ($manifest.name -ne 'sap-bdc' -or $manifest.version -ne $numero -or
    $marketplace.name -ne 'inetum-sap-bdc' -or -not (Test-Path -LiteralPath $instalador -PathType Leaf)) {
    throw 'El paquete no corresponde a la version solicitada.'
}
$versionDatos = if ($datosAnteriores) {
    (Leer-Manifiesto (Join-Path $paquete $rutaDatos)).version
}
$respaldo = Join-Path $temporal 'respaldo'
if ($actual) {
    & robocopy $destinoCompleto $respaldo /E /XJ /R:2 /W:2 /NP /NJH /NJS /NFL /NDL | Out-Null
    if ($LASTEXITCODE -ge 8) { throw 'No se pudo respaldar el marketplace antes de actualizar.' }
}
try {
    '' | & $instalador $destinoCompleto '--sin-pausa'
    if ($LASTEXITCODE -ne 0) { throw 'El instalador devolvio un error.' }
    $registrado = @(Plugin-Registrado)
    if ($registrado.Count -ne 1 -or $registrado[0].version -ne $numero) {
        throw 'Claude Code no registro la version esperada.'
    }
    if ($datosAnteriores -and (Plugin-Registrado 'sap-bdc-datos').version -ne $versionDatos) {
        throw 'Claude Code no registro la version esperada del plugin de datos.'
    }
} catch {
    $fallo = $_.Exception.Message
    $anterior = Join-Path $respaldo 'instalar.cmd'
    if (Test-Path -LiteralPath $anterior) {
        '' | & $anterior $destinoCompleto '--sin-pausa'
        if ($LASTEXITCODE -eq 0 -and (Plugin-Registrado).version -eq $actual -and
            (-not $datosAnteriores -or (Plugin-Registrado 'sap-bdc-datos').version -eq $datosAnteriores.version)) {
            throw "$fallo Version anterior restaurada: $actual."
        }
        throw "$fallo La restauracion automatica no se pudo verificar. Respaldo: $respaldo"
    }
    throw "$fallo Paquete verificado: $zip"
}
Write-Host "Version $numero verificada en Claude Code. Abre una sesion nueva."
