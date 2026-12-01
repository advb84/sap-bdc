@echo off
REM Instala o actualiza los plugins del equipo SAP BDC (marketplace sap-bdc) en este PC.
REM 1) Copia el marketplace a una carpeta LOCAL  2) lo registra en Claude Code  3) instala los plugins.
REM Se ejecuta desde la carpeta descomprimida del zip. Para actualizar, descomprime el zip nuevo y vuelve a ejecutarlo.
REM Despues de instalar, la carpeta descomprimida ya no hace falta.
REM Uso: instalar.cmd                    -> instala en C:\Claude\plugins\sap-bdc
REM      instalar.cmd <carpeta destino>  -> instala en otra carpeta local
REM      instalar.cmd <destino> --solo-copiar   (pruebas: no toca Claude Code)
setlocal EnableExtensions DisableDelayedExpansion
set "NO_PAUSA="
if /I "%~2"=="--sin-pausa" set "NO_PAUSA=1"
set "ORIGEN=%~dp0"
if "%ORIGEN:~-1%"=="\" set "ORIGEN=%ORIGEN:~0,-1%"
set "DESTINO=%~1"
if "%DESTINO%"=="" set "DESTINO=C:\Claude\plugins\sap-bdc"
for %%I in ("%DESTINO%") do set "DESTINO=%%~fI"
if "%DESTINO:~-1%"=="\" goto :fin_error

echo.
echo === Plugins SAP BDC para Claude Code
echo     Origen : %ORIGEN%
echo     Destino: %DESTINO%
echo.

if not exist "%ORIGEN%\.claude-plugin\marketplace.json" (
  echo [ERROR] No encuentro .claude-plugin\marketplace.json junto a este script.
  echo         Descomprime el zip completo ^(no lo ejecutes desde dentro del zip^).
  goto :fin_error
)

if exist "%DESTINO%\." if not exist "%DESTINO%\.claude-plugin\marketplace.json" (
  dir /a /b "%DESTINO%" 2>nul | findstr /R "." >nul
  if not errorlevel 1 (
    echo [ERROR] El destino contiene archivos y no es una carpeta del marketplace.
    goto :fin_error
  )
)
if exist "%DESTINO%\.claude-plugin\marketplace.json" (
  findstr /C:"sap-bdc" "%DESTINO%\.claude-plugin\marketplace.json" >nul
  if errorlevel 1 (
    echo [ERROR] El destino corresponde a otro marketplace.
    goto :fin_error
  )
)

if /I "%ORIGEN%"=="%DESTINO%" (
  echo Ya estas en la copia local: no hay nada que copiar.
) else (
  echo [1/3] Copiando a la carpeta local...
  robocopy "%ORIGEN%" "%DESTINO%" /MIR /XJ /XD _publicar .git __pycache__ /XF *.pyc /R:2 /W:2 /NP /NJH /NJS /NFL /NDL >nul
  if errorlevel 8 (
    echo [ERROR] No se ha podido copiar. Descomprime el zip completo en una carpeta y ejecuta instalar.cmd desde ella.
    goto :fin_error
  )
  echo       Copiado.
)

if /I "%~2"=="--solo-copiar" goto :fin_ok

where claude >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Claude Code no esta instalado en la terminal o no esta en el PATH.
  echo         Instalalo desde PowerShell con:  irm https://claude.ai/install.ps1 ^| iex
  echo         y vuelve a ejecutar este script en una ventana nueva.
  goto :fin_error
)

echo [2/3] Registrando el marketplace...
call :existe_claude marketplace sap-bdc
if errorlevel 2 goto :fin_error
if errorlevel 1 (
  call claude plugin marketplace add "%DESTINO%"
  if errorlevel 1 goto :fin_error
) else (
  call claude plugin marketplace update sap-bdc
  if errorlevel 1 goto :fin_error
  echo       Ya estaba registrado: actualizado.
)

echo [3/3] Instalando plugins...
call :existe_claude plugin sap-bdc@sap-bdc
if errorlevel 2 goto :fin_error
if errorlevel 1 (
  call claude plugin install sap-bdc@sap-bdc
  if errorlevel 1 goto :fin_error
) else (
  call claude plugin update sap-bdc@sap-bdc
  if errorlevel 1 goto :fin_error
  echo       sap-bdc ya estaba instalado: actualizado.
)

call :existe_claude plugin sap-bdc-datos@sap-bdc
if errorlevel 2 goto :fin_error
if errorlevel 1 (
  echo.
  echo El plugin de datos permite a Claude consultar datos de los tenants configurados.
  echo Necesita Python 3.10+ y un OAuth Client "Technical User" en cada tenant.
  if defined NO_PAUSA goto :parche_datos
  choice /C SN /M "Instalar tambien el plugin de datos (sap-bdc-datos)"
  if errorlevel 2 goto :parche_datos
  call claude plugin install sap-bdc-datos@sap-bdc
  if errorlevel 1 goto :fin_error
) else (
  call claude plugin update sap-bdc-datos@sap-bdc
  if errorlevel 1 goto :fin_error
  echo       sap-bdc-datos ya estaba instalado: actualizado.
)

:parche_datos
set "RAIZ_CLAUDE=%USERPROFILE%\.claude"
if defined CLAUDE_CONFIG_DIR set "RAIZ_CLAUDE=%CLAUDE_CONFIG_DIR%"
set "PYDATOS=%RAIZ_CLAUDE%\plugins\data\sap-bdc-datos-sap-bdc\.venv\Scripts\python.exe"
if exist "%PYDATOS%" (
  "%PYDATOS%" "%DESTINO%\plugins\sap-bdc-datos\herramientas\parche_cli_datasphere.py"
  if errorlevel 1 goto :fin_error
  echo       Servidor de datos: parches al dia.
)

:fin_ok
echo.
echo === Listo.
echo Siguiente paso: abre Claude Code en C:\Claude\tenants y escribe  /sap-bdc:init
echo Si ya tenias una sesion abierta, escribe  /reload-plugins  o abre una nueva.
echo Plugin de datos: ejecuta  /sap-bdc-datos:configurar  y conecta cada tenant con  /sap-bdc-datos:conectar
echo.
if not defined NO_PAUSA pause
exit /b 0

:fin_error
echo [ERROR] Instalacion o actualizacion incompleta.
echo.
if not defined NO_PAUSA pause
exit /b 1

:existe_claude
set "TIPO_CLAUDE=%~1"
set "NOMBRE_CLAUDE=%~2"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; if ($env:TIPO_CLAUDE -eq 'marketplace') { $lista = claude plugin marketplace list --json; $campo = 'name' } else { $lista = claude plugin list --json; $campo = 'id' }; if ($LASTEXITCODE -ne 0) { exit 2 }; if (($lista -join [Environment]::NewLine | ConvertFrom-Json) | Where-Object { $_.$campo -eq $env:NOMBRE_CLAUDE }) { exit 0 }; exit 1"
exit /b %errorlevel%
