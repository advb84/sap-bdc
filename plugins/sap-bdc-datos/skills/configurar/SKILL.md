---
name: configurar
description: Instala o repara el servidor MCP de SAP Datasphere del plugin sap-bdc-datos (Python, paquete sap-datasphere-mcp y parche de Windows) y comprueba la conexión con el tenant inetum-bdc. Úsala cuando el usuario pida configurar los datos de inetum-bdc o cuando el servidor sap-datasphere-inetum-bdc del plugin no arranque.
disable-model-invocation: true
---

# Configurar el servidor MCP de inetum-bdc

Rutas: carpeta de datos del plugin `${CLAUDE_PLUGIN_DATA}` (en adelante, `<DATA>`) y herramientas `${CLAUDE_PLUGIN_ROOT}/herramientas` (en adelante, `<HERR>`).

Nunca pidas ni muestres el Client ID ni el Secret en el chat.

1. **Python:** comprueba `python --version` (3.10 o superior). Si no está, o `python` abre Microsoft Store, explica cómo instalar Python 3.11/3.12 desde python.org marcando *Add python.exe to PATH* (y desactivar los alias de ejecución de Windows), y para.
2. **Servidor:** si no existe `<DATA>/.venv/Scripts/sap-datasphere-mcp.exe`, explica que vas a crear un entorno de Python y descargar `sap-datasphere-mcp` 2.0.3 de PyPI, pide OK y ejecuta:
   - `python -m venv "<DATA>/.venv"`
   - `"<DATA>/.venv/Scripts/python" -m pip install --upgrade pip`
   - `"<DATA>/.venv/Scripts/python" -m pip install sap-datasphere-mcp==2.0.3`
3. **Parches del servidor:** `"<DATA>/.venv/Scripts/python" "<HERR>/parche_cli_datasphere.py"`. Si responde que ya estaba aplicado, es correcto. Sin él, el servidor no encuentra el CLI de Datasphere y no puede consultar objetos con parámetros. `instalar.cmd` lo vuelve a aplicar en cada actualización. Si el paquete se reinstala, se aplica de nuevo.
4. **CLI:** comprueba `datasphere --version`. Algunas herramientas del servidor lo usan con el login de la persona (`inetum-bdc\scripts\login.cmd`).
5. **Credenciales:** el plugin las pide al activarse (Client ID y Secret del OAuth Client *Technical User* de `inetum-bdc`: Client Credentials, roles de solo lectura). Si no las introdujo o hay que cambiarlas: que escriba `/plugin configure sap-bdc-datos@inetum-sap-bdc` en Claude Code. Se guardan cifradas en el almacén de credenciales del sistema, no en ficheros.
6. **Registro manual antiguo:** ejecuta `claude mcp list`. Si aparece `sap-datasphere-inetum-bdc` registrado a mano (no el del plugin), avisa de que habría dos servidores contra el mismo tenant y propone quitarlo con `claude mcp remove sap-datasphere-inetum-bdc -s user` (solo con OK del usuario) y revocar en el tenant ese secret, que estaba escrito en `.claude.json`.
7. **Activar:** pide al usuario que ejecute `/reload-plugins` (o abra una sesión nueva) y, después, que te pida *«Ejecuta test_connection de inetum-bdc»*. Comprueba: `mode` = `real`, `base_url` = `https://inetum-sapbdc-ds.eu10.hcs.cloud.sap` y `oauth_status.has_token` = `true`.

Para conectar además un tenant de cliente (otro que no sea `inetum-bdc`), usa `/sap-bdc-datos:conectar`.

Resume qué se ha hecho y qué falta.
