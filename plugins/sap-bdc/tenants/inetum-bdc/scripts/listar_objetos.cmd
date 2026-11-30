@echo off
REM Uso: listar_objetos.cmd ESPACIO   -> guarda el inventario en espacios\ESPACIO\inventario
REM Trae hasta 200 objetos por tipo (limite por pagina del CLI). Para espacios mayores, pide el inventario a Claude Code: pagina con --skip.
if "%~1"=="" (echo Uso: listar_objetos.cmd ESPACIO & exit /b 1)
call "%~dp0..\tenant.cmd"
set OUT=%~dp0..\espacios\%~1\inventario
if not exist "%OUT%" mkdir "%OUT%"
for %%T in (local-tables remote-tables views analytic-models replication-flows transformation-flows data-flows task-chains data-access-controls) do (
  echo %%T...
  call datasphere objects %%T list --space %~1 --top 200 --host "%DSP_HOST%" > "%OUT%\%%T.json" 2>&1
)
echo Inventario guardado en %OUT%
pause
