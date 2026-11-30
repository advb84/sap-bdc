# Plugins de Claude Code — equipo SAP BDC de Inetum

Marketplace `inetum-sap-bdc` con dos plugins:

| Plugin | Para qué |
|---|---|
| `sap-bdc` | Workspace por tenant y espacio, norma de nomenclatura v2, ejemplos CSN validados de todos los tipos (incluidas vistas gráficas), tenant `inetum-bdc` preconfigurado y flujos con confirmación antes de escribir y cuadre de datos |
| `sap-bdc-datos` | Opcional. Consultar datos desde Claude por MCP: `inetum-bdc` ya configurado y tenants de cliente con `/sap-bdc-datos:conectar`; credenciales siempre cifradas |

Se reparten como un **zip** (`inetum-sap-bdc_v<versión>.zip`) y se **instalan en el PC de cada persona** (`C:\Claude\plugins\inetum-sap-bdc`). Después de instalar, la carpeta descomprimida ya no hace falta.

## Instalar (una vez por persona)
Requisitos: app de escritorio de Claude y Claude Code en la terminal, Node.js 20–24 y `npm install -g @sap/datasphere-cli`. Para el plugin de datos, además, Python 3.10+.

1. Descomprimir el zip (clic derecho → *Extraer todo*) y ejecutar **`instalar.cmd`** desde la carpeta descomprimida (doble clic). Si Windows avisa de que el archivo viene de internet, antes de descomprimir: clic derecho en el zip → *Propiedades* → marcar *Desbloquear*. Copia el marketplace a `C:\Claude\plugins\inetum-sap-bdc`, lo registra en Claude Code, instala `sap-bdc` y pregunta si instalar también `sap-bdc-datos`.
2. Abrir Claude Code en `C:\Claude\tenants` y ejecutar:
   ```
   /sap-bdc:init
   ```
3. Login del CLI: crear el OAuth Client *Interactive Usage* (Redirect URI `http://localhost:8080`) y ejecutar `inetum-bdc\scripts\login.cmd`.
4. Si se instaló el plugin de datos: introducir el Client ID y el Secret del OAuth Client *Technical User* con `/plugin configure sap-bdc-datos@inetum-sap-bdc` en Claude Code y ejecutar `/sap-bdc-datos:configurar`.

## Actualizar
Descomprimir el zip nuevo y volver a ejecutar `instalar.cmd`: copia la versión nueva al PC y actualiza los plugins. Se aplica en la siguiente sesión de Claude Code (o con `/reload-plugins`). El workspace (`C:\Claude\tenants`) no se toca.

## Publicar una versión (responsable del plugin)
1. Editar en la copia de trabajo `C:\Claude\sap-bdc-plugins` y subir la `version` del `plugin.json` modificado. Si los ejemplos CSN se han mejorado en el workspace (`C:\Claude\tenants\_referencias\csn`), tráelos al plugin ya anonimizados con:
   ```
   python _publicar\sincronizar_referencias.py --simular
   python _publicar\sincronizar_referencias.py
   ```
   El script se niega a copiar si queda algún nombre de tenant, espacio, cliente o ruta personal.
2. Probar en local y generar el zip; el script valida y solo empaqueta si todo pasa:
   ```
   powershell -ExecutionPolicy Bypass -File _publicar\publicar.ps1
   ```
   Deja `inetum-sap-bdc_v<versión>.zip` en `_publicar\salida\` (sin `_publicar`, `.git` ni cachés).
3. Enviar el zip al equipo **por un canal interno** (Teams, correo corporativo) y avisar de que lo descompriman y ejecuten `instalar.cmd`.
4. Un plugin indica a Claude Code qué hacer en el PC de cada persona: el equipo solo debe instalar el zip que envía el responsable, nunca uno reenviado o modificado.

## Mantener
- Ejemplos CSN: `plugins/sap-bdc/referencias/csn/` (índice en su `README.md`).
- Norma de nomenclatura: `plugins/sap-bdc/referencias/nomenclatura.md`.
- Documentos con formato Inetum: `plugins/sap-bdc/referencias/documentos/` (librería `inetum_docx.py` y `exportar_pdf.ps1`; usa la guía como plantilla, así que si cambia la guía, comprueba que la librería sigue generando bien).
- Conocimiento compartido de un tenant: `plugins/sap-bdc/tenants/<alias>/conocimiento.md`.
- Herramientas MCP (conectar tenants de cliente, lanzador, limpieza de secretos): `plugins/sap-bdc-datos/herramientas/`.
- Guía: se genera con `python _publicar\gen_guia.py` (sube `VERSION` en el script) y `powershell -ExecutionPolicy Bypass -File plugins\sap-bdc\referencias\documentos\exportar_pdf.ps1 <guia.docx>`. Deja en `guia\` solo la última versión: la librería de documentos la usa como plantilla.
- Validar: `claude plugin validate C:\Claude\sap-bdc-plugins`.
