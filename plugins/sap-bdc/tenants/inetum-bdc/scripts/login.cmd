@echo off
REM Login del CLI contra este tenant. Pide Client ID y Secret (OAuth Client "Interactive Usage").
call "%~dp0..\tenant.cmd"
echo Tenant: %DSP_TENANT%  (%DSP_HOST%)
call datasphere login --host "%DSP_HOST%" --authorization-url "%DSP_AUTH_URL%" --token-url "%DSP_TOKEN_URL%" --browser edge
call datasphere spaces list --host "%DSP_HOST%"
pause
