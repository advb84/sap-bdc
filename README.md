# Plugins de Claude Code — equipo SAP BDC de Inetum

Marketplace `inetum-sap-bdc` con dos plugins:

| Plugin | Para qué |
|---|---|
| `sap-bdc` | Workspace por tenant y espacio, norma de nomenclatura v2, ejemplos CSN validados de todos los tipos (incluidas vistas gráficas), tenant `inetum-bdc` preconfigurado y flujos con confirmación antes de escribir y cuadre de datos |
| `sap-bdc-datos` | Opcional. Consultar datos desde Claude por MCP: `inetum-bdc` ya configurado y tenants de cliente con `/sap-bdc-datos:conectar`; credenciales siempre cifradas |

Descarga el **ZIP de instalación** en [GitHub Releases](https://github.com/advb84/sap-bdc/releases). Los plugins se **instalan en el PC de cada persona** (`C:\Claude\plugins\inetum-sap-bdc`). Después de instalar, la carpeta descomprimida ya no hace falta.

## Instalar (una vez por persona)
Requisitos: app de escritorio de Claude y Claude Code en la terminal, Node.js 20–24 y `npm install -g @sap/datasphere-cli`. Para la revisión local, el inventario y el plugin de datos se necesita Python 3.10+.

1. Descomprimir el zip (clic derecho → *Extraer todo*) y ejecutar **`instalar.cmd`** desde la carpeta descomprimida (doble clic). Si Windows avisa de que el archivo viene de internet, antes de descomprimir: clic derecho en el zip → *Propiedades* → marcar *Desbloquear*. Copia el marketplace a `C:\Claude\plugins\inetum-sap-bdc`, lo registra en Claude Code, instala `sap-bdc` y pregunta si instalar también `sap-bdc-datos`.
2. Abrir Claude Code en `C:\Claude\tenants` y ejecutar:
   ```
   /sap-bdc:init
   ```
3. Login del CLI: crear el OAuth Client *Interactive Usage* (Redirect URI `http://localhost:8080`) y ejecutar `inetum-bdc\scripts\login.cmd`.
4. Si se instaló el plugin de datos: introducir el Client ID y el Secret del OAuth Client *Technical User* con `/plugin configure sap-bdc-datos@inetum-sap-bdc` en Claude Code y ejecutar `/sap-bdc-datos:configurar`.

## Actualizar
Descomprimir el zip nuevo y volver a ejecutar `instalar.cmd`: copia la versión nueva al PC y actualiza los plugins. Se aplica en la siguiente sesión de Claude Code (o con `/reload-plugins`). El workspace (`C:\Claude\tenants`) no se toca.

## Consultar o refrescar un inventario

- `/sap-bdc:inventario` resume la copia local del tenant y espacio seleccionados, e indica su fecha si está disponible.
- `/sap-bdc:inventario actualizar` exporta el inventario con el CLI por el host del tenant. Conserva la última copia válida si falla una página. Las copias fechadas quedan en `inventario/historial/`.
- `/sap-bdc:inventario cambios` compara las dos últimas copias completas del espacio. Solo informa cambios en los campos del listado exportado.

## Publicar una versión

1. Incrementa la versión del manifiesto del plugin que cambió y prepara un commit revisable.
2. Ejecuta las pruebas offline y valida los manifiestos con Claude Code. Empaqueta el commit con `git archive`.
3. Publica el ZIP adjunto en GitHub Releases. Identifica las candidatas como pre-release de validación. Marca como Latest solo una versión estable aprobada. Incluye cambios, pruebas, limitaciones e instrucciones de instalación y rollback.
4. Si necesitas corregir una versión ya publicada, prepara un número nuevo. Conserva el ZIP de la versión anterior como referencia de rollback.

## Mantener
- Ejemplos CSN: `plugins/sap-bdc/referencias/csn/` (índice en su `README.md`).
- Norma de nomenclatura: `plugins/sap-bdc/referencias/nomenclatura.md`.
- Documentos con formato Inetum: `plugins/sap-bdc/referencias/documentos/` (librería `inetum_docx.py` y `exportar_pdf.ps1`; usa la guía como plantilla, así que si cambia la guía, comprueba que la librería sigue generando bien).
- Conocimiento compartido de un tenant: `plugins/sap-bdc/tenants/<alias>/conocimiento.md`.
- Herramientas MCP (conectar tenants de cliente, lanzador, limpieza de secretos): `plugins/sap-bdc-datos/herramientas/`.
- Guía: se genera con `python _publicar\gen_guia.py` (sube `VERSION` en el script) y `powershell -ExecutionPolicy Bypass -File plugins\sap-bdc\referencias\documentos\exportar_pdf.ps1 <guia.docx>`. Deja en `guia\` solo la última versión: la librería de documentos la usa como plantilla.
- Validar: `claude plugin validate C:\Claude\sap-bdc-plugins`.
