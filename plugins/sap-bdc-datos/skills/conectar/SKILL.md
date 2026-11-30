---
name: conectar
description: Conecta Claude Code por MCP con un tenant de SAP Datasphere de cliente (que no sea inetum-bdc), o cambia su secret, guardando las credenciales en el Administrador de credenciales de Windows. Úsala cuando el usuario pida consultar datos, conectar el MCP o renovar el secret de un tenant distinto de inetum-bdc.
---

# Conectar un tenant de cliente por MCP

Herramientas: `${CLAUDE_PLUGIN_ROOT}/herramientas` (en adelante, `<HERR>`). Entorno de Python del plugin: `${CLAUDE_PLUGIN_DATA}/.venv`.

**Nunca pidas ni muestres el Client ID ni el Secret en el chat.** Los escribe la persona en su terminal.

1. **Tenant:** el alias es el que el usuario escribe tras el comando (`$ARGUMENTS`) y coincide con el nombre de la carpeta del tenant en el workspace. Si no lo da, lista las carpetas del workspace que tienen `tenant.cmd` (salvo `_plantilla` e `inetum-bdc`) y pregunta cuál. Usa en los pasos siguientes el alias exactamente como se llama la carpeta. Debe existir `<workspace>\<ALIAS>\tenant.cmd` con `DSP_HOST` y `DSP_TOKEN_URL`; si no, haz antes el alta del tenant (skill `sap-bdc:datasphere`, flujo A). `inetum-bdc` no va por aquí: va por este mismo plugin con `/plugin configure sap-bdc-datos@inetum-sap-bdc`.
2. **Servidor:** si no existe `${CLAUDE_PLUGIN_DATA}/.venv/Scripts/python.exe`, ejecuta antes los pasos 1–3 de `/sap-bdc-datos:configurar`.
3. **OAuth Client:** que la persona cree en el tenant (*System > Administration > App Integration*) un OAuth Client **Technical User**, *Client Credentials*, con roles de solo lectura. Espera a que diga que lo tiene.
4. **Conectar:** pídele que ejecute en su terminal (en la app de escritorio, en el panel *Terminal*):
   ```
   powershell -ExecutionPolicy Bypass -File "<HERR>\conectar_tenant.ps1" <ALIAS> -Workspace "<workspace>"
   ```
   Escribe el comando con la ruta real de `<HERR>` y el alias ya puestos, listo para copiar. Explícale qué hace: lee las URLs de `<workspace>\<ALIAS>\tenant.cmd` (así sabe a qué tenant conectarse), pide Client ID y Secret sin mostrarlos, los guarda en Windows como `sap-datasphere-mcp:<ALIAS>` y registra el servidor `sap-datasphere-<alias>`. Si ya había un registro antiguo con el secret escrito, pregunta si lo sustituye.
5. **Probar:** que abra una **sesión nueva** de Claude Code (`/reload-plugins` no carga los servidores registrados con `claude mcp add`) y te pida *«Ejecuta test_connection de <ALIAS>»*. Comprueba `mode` = `real`, `base_url` = `DSP_HOST` del `tenant.cmd` y `oauth_status.has_token` = `true`. Si venía de un registro antiguo, recuérdale revocar el secret viejo en el tenant.

**Cambiar el secret:** el mismo comando del paso 4 y una sesión nueva.
**Quitar un tenant:** `claude mcp remove sap-datasphere-<alias> -s user` y `cmdkey /delete:sap-datasphere-mcp:<ALIAS>` (los ejecuta la persona, o tú con su OK).
**Perfil de herramientas:** `lean` por defecto; para todas, añadir `set DSP_MCP_PROFILE=full` al `tenant.cmd`.

Resume qué se ha hecho y qué falta.
