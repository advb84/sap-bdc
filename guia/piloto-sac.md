# Piloto de SAP Analytics Cloud

Conector local y opcional para buscar historias y sus IDs de modelo SAC visibles. El catálogo se reutiliza en memoria cinco minutos. Claude recibe páginas de hasta 30 historias. El piloto registra el cruce con Datasphere como «sin comprobar». Para confirmarlo hace falta una asociación verificada al host, espacio y objeto de origen.

## Configuración

1. Usa un cliente OAuth autorizado de SAC con acceso a Story Listing.
2. En un entorno virtual local, instala `plugins/sap-bdc-datos/herramientas/requirements-sac.txt` con pip.
3. Proporciona `SAC_HOST`, `SAC_TOKEN_URL`, `SAC_CLIENT_ID` y `SAC_CLIENT_SECRET` en el entorno local del proceso que inicia Claude Code. Mantén el secreto fuera del chat, Git y la configuración MCP. Usa una sesión y un entorno por tenant.
4. En Claude Code registra el servidor indicando las rutas absolutas locales al Python del entorno virtual y a `sac_mcp.py`.

```powershell
claude mcp add --transport stdio --scope local sap-sac -- "RUTA_A_PYTHON.EXE" "RUTA_A_SAC_MCP.PY"
```

Comprueba `/mcp` en una sesión nueva. Pide «Busca historias de presupuesto en SAC en modo lectura, máximo 10». El conector consulta metadatos de historias y se autentica con OAuth. Para repetir la consulta contra SAC y descartar la copia en memoria indica `refrescar=true`.

- [API REST de SAP Analytics Cloud](https://help.sap.com/docs/SAP_ANALYTICS_CLOUD/14cac91febef464dbb1efce20e3f1613/3ccfab3348dd407db089accb66cff9a2.html)
- [Conexión MCP de Claude Code](https://code.claude.com/docs/en/mcp)
