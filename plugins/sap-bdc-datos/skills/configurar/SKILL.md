---
name: configurar
description: Instala o repara el servidor MCP de SAP Datasphere del plugin sap-bdc-datos (Python, paquete sap-datasphere-mcp y parche de Windows). Úsala cuando el usuario pida configurar el servidor MCP o cuando este no arranque.
disable-model-invocation: true
---

# Configurar el servidor MCP

Rutas: carpeta de datos del plugin `${CLAUDE_PLUGIN_DATA}` (en adelante, `<DATA>`) y herramientas `${CLAUDE_PLUGIN_ROOT}/herramientas` (en adelante, `<HERR>`).

Nunca pidas ni muestres el Client ID ni el Secret en el chat.

1. **Python:** comprueba `python --version` (3.10 o superior). Si no está, o `python` abre Microsoft Store, explica cómo instalar Python 3.11/3.12 desde python.org marcando *Add python.exe to PATH* (y desactivar los alias de ejecución de Windows), y para.
2. **Servidor:** si no existe `<DATA>/.venv/Scripts/sap-datasphere-mcp.exe`, explica que vas a crear un entorno de Python y descargar `sap-datasphere-mcp` 2.0.3 de PyPI, pide OK y ejecuta:
   - `python -m venv "<DATA>/.venv"`
   - `"<DATA>/.venv/Scripts/python" -m pip install --upgrade pip`
   - `"<DATA>/.venv/Scripts/python" -m pip install sap-datasphere-mcp==2.0.3`
3. **Parches del servidor:** `"<DATA>/.venv/Scripts/python" "<HERR>/parche_cli_datasphere.py"`. Si responde que ya estaba aplicado, es correcto. Sin él, el servidor no encuentra el CLI de Datasphere y no puede consultar objetos con parámetros. `instalar.cmd` lo vuelve a aplicar en cada actualización. Si el paquete se reinstala, se aplica de nuevo.
4. **CLI:** comprueba `datasphere --version`. Algunas herramientas del servidor lo usan con el login de la persona con el script de login de su tenant.


5. **Activar:** abre una sesión nueva y usa `/sap-bdc-datos:conectar <alias>` para registrar el tenant elegido. Comprueba después que `test_connection` devuelve `mode=real` y que `base_url` coincide con `DSP_HOST` del tenant.

Resume qué se ha hecho y qué falta.
