# SAP Datasphere — Inetum BDC (datos)

Permite a Claude Code **consultar datos** de SAP Datasphere (vistas y modelos expuestos para consumo) y ejecutar task chains, por MCP. Las credenciales nunca quedan escritas en ficheros.

| Tenant | Cómo se conecta |
|---|---|
| `inetum-bdc` | Ya viene en el plugin. Credenciales con `/plugin configure sap-bdc-datos@inetum-sap-bdc` (cifradas por Claude Code) |
| Cualquier otro (clientes) | `/sap-bdc-datos:conectar`: un script guarda las credenciales en el Administrador de credenciales de Windows y registra el servidor |

## Vigilante de cargas
Está en el plugin `sap-bdc` (`/sap-bdc:vigilante`) y usa el servidor de datos de este plugin para leer el historial de cargas de cada tenant conectado.

Depende de `sap-bdc`, que se instala solo.

## Instalar
1. Requisitos: Python 3.10+ en el PATH y, en cada tenant, un OAuth Client *Technical User* (Client Credentials, solo lectura).
2. `/sap-bdc-datos:configurar`: crea el entorno de Python, instala `sap-datasphere-mcp` 2.0.3, aplica el parche de Windows y comprueba la conexión con inetum-bdc.

## Herramientas (`herramientas\`)
| Fichero | Para qué |
|---|---|
| `conectar_tenant.ps1 <ALIAS>` | Conecta un tenant de cliente o cambia su secret (lo ejecuta la persona) |
| `lanzar_mcp.py` | Arranca el servidor de un tenant de cliente: URLs de su `tenant.cmd`, credencial de Windows |
| `credman.ps1` | Lectura y escritura del Administrador de credenciales (lo usan los otros scripts) |
| `limpiar_secretos_transcripciones.ps1` | Tapa con `***` secretos que hayan quedado en transcripciones de Claude Code |
| `parche_cli_datasphere.py` | Parches del equipo sobre el servidor: CLI en Windows, consultas con parámetros, `get_asset_variables`, tildes y sesión HTTP |
| `autoparche.ps1` | Lo ejecuta el *hook* de inicio de sesión (`hooks/hooks.json`): aplica los parches que falten y calla si ya están |

## Parches automáticos
Al abrir cada sesión de Claude Code, el plugin comprueba que el servidor tiene los parches del equipo y aplica los que falten. Si los aplica, Claude avisa de que hay que abrir una sesión nueva para usarlos. Para repartir un parche nuevo basta con publicar una versión del plugin: no hay que hacer nada más en cada PC. `instalar.cmd` también los aplica al instalar o actualizar.

## Si venías de un registro manual
`/sap-bdc-datos:configurar` (inetum-bdc) y `conectar_tenant.ps1` (clientes) detectan el registro antiguo y proponen sustituirlo. Después, revoca en el tenant el secret viejo: estuvo escrito en `.claude.json`.
