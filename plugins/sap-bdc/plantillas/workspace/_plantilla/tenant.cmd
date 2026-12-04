@echo off
REM Copia la carpeta _plantilla como tenants\<alias> y rellena estos valores (sin credenciales)
set DSP_TENANT=<alias>
set DSP_HOST=https://<tenant>.<region>.hcs.cloud.sap
set DSP_AUTH_URL=https://<subdominio>.authentication.<region>.hana.ondemand.com/oauth/authorize
set DSP_TOKEN_URL=https://<subdominio>.authentication.<region>.hana.ondemand.com/oauth/token
REM Opcional: herramientas del servidor MCP (lean por defecto; auditoria = solo lectura; full = todas)
REM set DSP_MCP_PROFILE=auditoria
REM set DSP_MCP_PROFILE=full
