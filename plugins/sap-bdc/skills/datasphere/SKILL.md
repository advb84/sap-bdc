---
name: datasphere
description: Trabajo del equipo SAP BDC de Inetum con cualquier tenant y espacio de SAP Datasphere — alta de tenant, inventario de espacios, análisis de datos, y creación, modificación o borrado por CLI (CSN) de tablas locales, vistas SQL y gráficas, dimensiones, textos, jerarquías, DAC, modelos analíticos con medidas restringidas y calculadas, replication/data/transformation flows y task chains, con nomenclatura v2 validada, confirmación antes de escribir y cuadre de datos. Úsala siempre que se mencione SAP Datasphere, DSP, BDC, un tenant, un espacio o un objeto de Datasphere.
---

# SAP Datasphere — equipo SAP BDC de Inetum

**Referencias del plugin:** `${CLAUDE_PLUGIN_ROOT}/referencias` (en adelante, `<REF>`). **Conocimiento de tenants compartidos:** `${CLAUDE_PLUGIN_ROOT}/tenants/<alias>/conocimiento.md`. **Flujo de revisión:** `${CLAUDE_PLUGIN_ROOT}/skills/revisor/SKILL.md`. Son de solo lectura.

Antes de nada:
1. Lee directamente `<REF>/reglas-operativas.md` del plugin activo y aplícalo durante toda la tarea.
2. Abre `<REF>/reglas.md` únicamente cuando necesites un apartado adicional: «CLI» para operar por CLI, «Consultar datos» antes de usar MCP o explorar datos, «Checklist de análisis» para diseñar modelos, «Formato CSN validado» para generar o modificar CSN y «Documentación» al cerrar un desarrollo. Localiza encabezados con Grep y lee sus rangos.
3. Para proponer nombres nuevos, lee la norma activa: `<alias>\docs\nomenclatura.md` si existe; si no, `<REF>/nomenclatura.md`.

## Flujo A — Alta de un tenant nuevo
1. Pide: alias (minúsculas y guiones, p. ej. `cliente-x-prd`), URL del tenant, Authorization URL y Token URL (en *System → Administration → App Integration*).
2. Comprueba que `<alias>` no existe; copia `_plantilla` del workspace a `<alias>` y rellena `tenant.cmd`.
3. Pasos que hace la persona (enuméralos y espera confirmación):
   - OAuth Client **Interactive Usage**, Redirect URI `http://localhost:8080`.
   - (Solo si va a usar MCP) OAuth Client **Technical User**, Client Credentials, roles de lectura.
   - Ejecutar `<alias>\scripts\login.cmd`.
4. Verifica con `datasphere spaces list --host <HOST>` y crea `<alias>\docs\aprendizajes.md` vacío con cabecera.
5. Pregunta si el cliente tiene convención de nomenclatura propia. Si la tiene, copia `<REF>/nomenclatura_plantilla.md` a `<alias>\docs\nomenclatura.md` y rellénala con el usuario.
6. (Opcional) Consulta de datos por MCP: con el plugin `sap-bdc-datos`, sigue `/sap-bdc-datos:conectar` (la persona ejecuta un script que guarda las credenciales en el Administrador de credenciales de Windows y registra el servidor). Si no tiene el plugin, recomiéndalo. **Nunca propongas `claude mcp add` con el Client ID o el Secret en la línea de comandos:** quedarían escritos en `.claude.json`.

## Flujo B — Inventario de un espacio

**Inventario ya exportado:** para conteos y consultas sobre un objeto concreto, ejecuta primero `python "<REF>/resumir_inventario.py" "<ruta del espacio>"`. Añade `--objeto <nombre técnico>` si hay un objeto foco. La salida contiene conteos por tipo, una muestra de nombres y, con el objeto foco, coincidencias y extractos de los README asociados. Usa ese resumen para responder. Abre un fichero original solo si se pide un listado completo, hacen falta campos adicionales o el resumen indica un problema. Declara las exportaciones ausentes. Si solo tienes una exportación, deja sin comprobar el estado actual en SAP, la completitud y los objetos expuestos. Si Python no está disponible, abre los tipos exportados y busca antecedentes por el nombre técnico dentro del espacio.

**Inventario nuevo:** para cada tipo (local-tables, remote-tables, views, analytic-models, replication-flows, transformation-flows, data-flows, task-chains, data-access-controls), ejecuta `datasphere objects <tipo> list --space <ESPACIO> --top 200 --host <HOST>`. El CLI devuelve como mucho 25 sin `--top` y 200 por página. Pagina con `--skip` hasta que una página devuelva menos de 200. Guarda los resultados en `<alias>\espacios\<ESPACIO>\inventario\<tipo>.json` y resume con el mismo script. Indica la nomenclatura que sugieren los nombres y los objetos expuestos si verificaste su exposición con MCP.

## Flujo C — Nuevo desarrollo (cualquier tipo de objeto)
1. Crea `<alias>\espacios\<ESPACIO>\<desarrollo>\` y `ref\`.
2. **Referencias:** parte del ejemplo de cada tipo en `<REF>/csn/` (índice `README.md`: qué muestra cada ejemplo, su estado y dónde va cada pieza). Exporta con `read` (solo lectura) el objeto origen a `ref\` para copiar tipos y etiquetas. Si el tipo o la pieza no tiene ejemplo (p. ej. variables del AM), pide crear uno en el editor y expórtalo; no inventes el formato.
3. **Análisis de datos** con el checklist de `reglas.md` (MCP o vista de exploración). Presenta hallazgos con cifras.
4. **Propuesta:** capas, filtros, medidas y atributos, con una tabla `Nombre técnico | Business name | Capa | Tipo | Justificación` según la nomenclatura v2. Valida cada nombre con la expresión regular de la norma y la coherencia variante ↔ semantic usage. Si la capa o el área no están claras, pregunta. Espera OK.
5. **Generación:** con un script `gen.py` en la carpeta del desarrollo, a partir de los ejemplos y del CSN origen:
   - vista Fact + AM: copia `<REF>/csn/ejemplo_gen.py`;
   - vistas gráficas: copia `<REF>/csn/ejemplo_vistas_graficas_gen.py` y cambia su `sys.path.insert(...)` para que apunte a `<REF>/csn` (ahí está `vista_grafica.py`).
   Valida que los JSON cargan y que no quedan nombres del ejemplo.
6. **Revisión y confirmación:** sigue «Revisar» y «Guardar y presentar» del flujo de revisión. Si el veredicto es ⛔, corrige y repite la revisión. Muestra el resumen, objetos (nombre técnico y business name), tenant, espacio y orden de creación. Espera OK.
7. **Creación** en orden de dependencias: tablas → vistas de texto → dimensiones → DAC → hechos → modelos analíticos → flujos → task chains. `datasphere objects <tipo> create --space <ESPACIO> --file-path <X>.json --host <HOST>`. Guarda salidas en `log_0X_*.txt`. Respuesta correcta: `Saved and deployed '<X>'` (los packages responden `Saved`).
8. **Validación:** relee con `read`; para vistas y AM compara agregados con el origen (mismos filtros) y presenta la tabla de cuadre; para vistas gráficas comprueba además que el diagrama abre en el editor; para medidas restringidas/calculadas valida cada una con datos; para task chains, con OK explícito para ejecutarlas, usa `run_task_chain` del MCP y revisa `get_task_history`. No des por terminado sin validar.
9. **README.md** del desarrollo y, si aplica, actualiza `<alias>\docs\aprendizajes.md`.

## Flujo D — Modificar un objeto existente
1. `read` a `ref\<X>_antes.json` (copia de seguridad).
2. No cambies el nombre técnico (es inmutable); si el rediseño requiere un objeto nuevo, nómbralo según la norma. Edita una copia, sigue «Revisar» y «Guardar y presentar» del flujo de revisión y muestra el diff, el informe y el impacto (consumidores aguas abajo si se conocen). Con un veredicto ⛔, corrige y repite la revisión. Espera OK.
3. En producción, sigue la práctica de copia del equipo (`reglas-operativas.md`).
4. `update --technical-name <X> --file-path ... --host <HOST>`, valida y registra en el README.

## Flujo E — Sustituir o borrar objetos
1. El nombre técnico no se puede renombrar: para cambiarlo, crea el objeto nuevo, repunta los dependientes, valida y borra el antiguo.
2. Antes de borrar: copia con `read` a `ref\borrados\`, avisa de consumidores externos (stories de SAC) y espera OK.
3. Borra en orden inverso de dependencias con `delete --technical-name <X> --force` (sin `--delete-anyway`). **Si va bien no devuelve nada:** verifica siempre con `list`.

## Flujo F — Preparar y programar una task chain
1. Identifica tenant, espacio, objetos, dependencias, hora, zona horaria y propietario. Con permiso de lectura, confirma el modo de cada tabla remota. Si replica en tiempo real, deja su réplica fuera de la cadena para conservar ese modo.
2. Lee `<REF>/csn/task_chains.md` y genera el CSN local con los pasos respaldados por ejemplos exportados. Para una tabla snapshot, busca primero una cadena exportable que use esa operación. Reutiliza una referencia compatible cuando exista.
3. Revisa el CSN y presenta el orden de ejecución, el tratamiento de fallos y el horario propuesto. Pide confirmación explícita para crear o modificar la cadena, probarla o activar el horario, según las acciones del plan.
4. Tras la prueba autorizada, configura el horario nativo si forma parte del OK. Verifica propietario, zona horaria y próxima ejecución, y registra el mecanismo para pausar el horario.

## Flujo G — Reordenar una vista gráfica
Para vistas nuevas, el generador `vista_grafica.py` distribuye automáticamente el diagrama. Para reordenar una vista gráfica exportada que ya existe, sigue «Distribución de diagramas gráficos» de `<REF>/csn/README.md`. Previsualiza antes de solicitar el OK de actualización del flujo D.

## Incidencias conocidas
| Síntoma | Solución |
|---|---|
| `datasphere` no reconocido | Usar `%APPDATA%\npm\datasphere.cmd`; comprobar `node -v` (20–24) |
| Error de autenticación del CLI | El usuario ejecuta `<alias>\scripts\login.cmd` |
| `Did not receive a code within 30 seconds` / `localhost:<puerto>?code=` rechazado | Redirect URI del OAuth Client distinta del puerto del CLI; alinear (`http://localhost:8080`) |
| `invalid_request ... client_id` | Client ID truncado: comillas; `datasphere logout`, `config secrets reset`, `config cache clean` |
| MCP `"mode": "mock"` o no arranca | inetum-bdc: `/plugin configure sap-bdc-datos@inetum-sap-bdc`. Tenant de cliente: volver a ejecutar `conectar_tenant.ps1 <ALIAS>` (`/sap-bdc-datos:conectar`) |
| MCP `datasphere CLI not found` | Falta el parche: `/sap-bdc-datos:configurar` |
| Dos servidores MCP contra el mismo tenant | Queda un registro manual antiguo: en inetum-bdc, `claude mcp remove sap-datasphere-inetum-bdc -s user`; en un cliente, `conectar_tenant.ps1` lo sustituye. Revocar después el secret viejo |
| Secret pegado en el chat por error | Revocarlo en el tenant, crear uno nuevo y ejecutar `limpiar_secretos_transcripciones.ps1` (herramientas de `sap-bdc-datos`) con la sesión cerrada |
| MCP: `entity_set does not match required pattern` o `Invalid parameters` al pasar parámetros | Servidor sin el parche de parámetros: volver a ejecutar `instalar.cmd` o `/sap-bdc-datos:configurar` y abrir una sesión nueva. Los parámetros van en `parameters`, no dentro de `entity_set` |
| MCP 400 `Unable to process parameter X: Invalid value` | Variable de selección múltiple o rango: la API OData no la admite (KBA 3501298). Copia del modelo con la variable de valor único o vista persistida |
| Informe del vigilante: «falta el agente de solo lectura» | `/sap-bdc:vigilante configurar` en ese PC (genera `%USERPROFILE%\.claude\agents\vigilante-cargas-<alias>.md`) |
| Objeto no visible por MCP | No está expuesto para consumo; usar `read` del CLI o vista de exploración expuesta |
| MCP 403 en una tabla local | Las tablas locales no se exponen: consultar un AM o una vista expuesta encima |
| MCP `get_task_log`: `unexpected keyword argument 'headers'` | Bug de sap-datasphere-mcp 2.0.3: usar `get_task_history` por objeto |
| `list` devuelve 25 objetos | Límite por defecto: `--top 200` / `--skip` |
| `delete` sin salida | Es lo normal si va bien: verificar con `list` |
| `contexts create`: `NAMESPACE_NOT_ALLOWED` | Los namespaces están reservados a contenido SAP/partners: no se crean |
| Nombres que empiezan por dígito salen como `_5AM_…` en `$metadata` OData | Normal; las consultas usan el nombre técnico tal cual |
| Tildes mal (`DescripciÃ³n`) al ver un JSON | `Get-Content` de PowerShell 5.1 lee ANSI: usa `-Encoding UTF8`; el fichero está bien |
