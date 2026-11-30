@echo off
REM Uso: comprobar_entorno.cmd <alias-tenant>   (p. ej. comprobar_entorno.cmd cliente-x-dev)
setlocal
if "%~1"=="" (echo Uso: comprobar_entorno.cmd ^<alias-tenant^> & exit /b 1)
if not exist "%~dp0%~1\tenant.cmd" (echo No existe la carpeta del tenant "%~1" & exit /b 1)
call "%~dp0%~1\tenant.cmd"
echo === Tenant: %DSP_TENANT%  (%DSP_HOST%)
echo.
echo === Node.js (debe ser v20 a v24)
call node -v || echo [ERROR] Node.js no instalado
echo.
echo === CLI de Datasphere
call datasphere --version || echo [ERROR] CLI no instalado: npm install -g @sap/datasphere-cli
echo.
echo === Sesion contra el tenant (lista de espacios)
call datasphere spaces list --host "%DSP_HOST%" || echo [AVISO] Sin sesion: ejecuta %~1\scripts\login.cmd
echo.
pause
