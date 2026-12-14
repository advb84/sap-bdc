# Plugins de Claude Code — equipo SAP BDC

Marketplace `sap-bdc` con dos plugins:

| Plugin | Para qué |
|---|---|
| `sap-bdc` | Workspace por tenant y espacio, norma de nomenclatura v2, ejemplos CSN validados de todos los tipos (incluidas vistas gráficas) y flujos con confirmación antes de escribir y cuadre de datos |
| `sap-bdc-datos` | Opcional. Consultar datos desde Claude por MCP: conecta cada tenant con `/sap-bdc-datos:conectar`; credenciales siempre cifradas |

Descarga el **ZIP de instalación** en [GitHub Releases](https://github.com/advb84/sap-bdc/releases). Los plugins se **instalan en el PC de cada persona** (`C:\Claude\plugins\sap-bdc`). Después de instalar, la carpeta descomprimida ya no hace falta.

## Instalar (una vez por persona)
Requisitos: app de escritorio de Claude y Claude Code en la terminal, Node.js 20–24 y `npm install -g @sap/datasphere-cli`. Para la revisión local, el inventario y el plugin de datos se necesita Python 3.10+.

1. Descomprimir el zip (clic derecho → *Extraer todo*) y ejecutar **`instalar.cmd`** desde la carpeta descomprimida (doble clic). Si Windows avisa de que el archivo viene de internet, antes de descomprimir: clic derecho en el zip → *Propiedades* → marcar *Desbloquear*. Copia el marketplace a `C:\Claude\plugins\sap-bdc`, lo registra en Claude Code, instala `sap-bdc` y pregunta si instalar también `sap-bdc-datos`.
2. Abrir Claude Code en `C:\Claude\tenants` y ejecutar:
   ```
   /sap-bdc:init
   ```
3. Login del CLI: crear el OAuth Client *Interactive Usage* (Redirect URI `http://localhost:8080`) y ejecutar el `scripts\login.cmd` del tenant que hayas dado de alta.
4. Si se instaló el plugin de datos: ejecutar `/sap-bdc-datos:configurar` y `/sap-bdc-datos:conectar <alias>`.

Si vienes de una candidata anterior, instala desde el ZIP completo. En `/plugin`, desactiva las dos entradas del catálogo anterior para evitar que ambas versiones carguen a la vez. Activa las entradas del marketplace `sap-bdc`. Se conservan las carpetas de los tenants. Para consultar datos, ejecuta `/sap-bdc-datos:configurar` y vuelve a registrar el alias elegido.

## Actualizar

En Windows puedes seguir instalando desde el ZIP completo de GitHub Releases. El paquete también incluye un actualizador de PowerShell que usa el acceso a GitHub configurado en Git y verifica el SHA-256 del archivo.

| Acción | PowerShell desde el ZIP descomprimido |
|---|---|
| Consultar la versión estable publicada | `.\actualizar.ps1` |
| Instalar la estable publicada | `.\actualizar.ps1 -Instalar` |
| Volver a RC16 durante el piloto | `.\actualizar.ps1 -Version 2.0.0-rc.16 -Instalar -PermitirRetroceso` |

Para usar un ZIP local añade `-Archivo <ZIP> -Sha256 <SHA-256 publicado>` e indica `-Version`. Elige el valor de SHA-256 de la publicación de confianza. Tras instalar o volver a una versión anterior, abre una nueva sesión de Claude Code.

Descomprimir el zip nuevo y volver a ejecutar `instalar.cmd`: copia la versión nueva al PC y actualiza los plugins. Se aplica en la siguiente sesión de Claude Code (o con `/reload-plugins`). El workspace (`C:\Claude\tenants`) no se toca.

El plugin de datos ofrece un [perfil MCP de auditoría por tenant](plugins/sap-bdc-datos/README.md#perfil-mcp-de-auditoría). Restringe las herramientas del servidor. El revisor de CSN sigue siendo el agente que evalúa las definiciones.

## Consultar o refrescar un inventario

- `/sap-bdc:inventario` resume la copia local del tenant y espacio seleccionados, e indica su fecha si está disponible.
- `/sap-bdc:inventario actualizar` exporta el inventario con el CLI por el host del tenant. Conserva la última copia válida si falla una página. Las copias fechadas quedan en `inventario/historial/`.
- `/sap-bdc:inventario cambios` compara las dos últimas copias completas del espacio. Solo informa cambios en los campos del listado exportado.

## Inventario de limpieza

Usa `/sap-bdc:limpieza` para un tenant y espacio de tu workspace. A partir de exportaciones locales, genera CSV con los estados de despliegue conocidos, referencias, errores estructurales y acciones recomendadas. El informe indica su cobertura y trata el consumo externo como pendiente de verificación.

## Publicar una versión

1. Incrementa la versión del manifiesto del plugin que cambió y prepara un commit revisable.
2. Ejecuta las pruebas offline y valida los manifiestos con Claude Code. Empaqueta el commit con `git archive`.
3. Publica el ZIP adjunto en GitHub Releases. Identifica las candidatas como pre-release de validación. Marca como Latest solo una versión estable aprobada. Incluye cambios, pruebas, limitaciones e instrucciones de instalación y rollback.
4. Si necesitas corregir una versión ya publicada, prepara un número nuevo. Conserva el ZIP de la versión anterior como referencia de rollback.

## Mantener
- Ejemplos CSN: `plugins/sap-bdc/referencias/csn/` (índice en su `README.md`).
- Norma de nomenclatura: `plugins/sap-bdc/referencias/nomenclatura.md`.
- Documentos con formato estándar: `plugins/sap-bdc/referencias/documentos/` (librería `sap_bdc_docx.py` y `exportar_pdf.ps1`; incluye un formato estándar y admite plantillas Word por tenant).
- Conocimiento compartido de un tenant: `plugins/sap-bdc/tenants/<alias>/conocimiento.md`.
- Herramientas MCP (conectar tenants de cliente, lanzador, limpieza de secretos): `plugins/sap-bdc-datos/herramientas/`.
- Guía: se genera con `python _publicar\gen_guia.py` (sube `VERSION` en el script) y `powershell -ExecutionPolicy Bypass -File plugins\sap-bdc\referencias\documentos\exportar_pdf.ps1 <guia.docx>`. Deja en `guia` solo la última versión: la librería de documentos la usa como plantilla.
- Validar: `claude plugin validate C:\Claude\sap-bdc-plugins`.
