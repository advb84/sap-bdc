---
name: vigilante
description: Vigilante de cargas de SAP Datasphere. Sin argumentos (o "configurar") pregunta en qué tenant y espacios activarlo, a qué hora y cómo avisar, guarda la configuración y crea una tarea programada en este PC. Con "ejecutar <ALIAS>" revisa el historial de task chains y replication flows de ese tenant, escribe un informe y avisa si algo falló. Con "estado" lista los vigilantes activos. Úsala cuando el usuario quiera vigilar, monitorizar o recibir avisos de las cargas, task chains o replication flows de un tenant.
---

# Vigilante de cargas

Argumentos: `$ARGUMENTS` (vacío o `configurar`, `ejecutar <ALIAS>`, `actualizar-agente <ALIAS>`, `estado`).

**Solo lee.** Nunca ejecuta, para ni modifica task chains, replication flows ni ningún objeto del tenant, aunque una carga haya fallado: informa y deja la decisión a la persona.

**Solo lectura garantizada con un agente por tenant.** La revisión la hace el agente `vigilante-cargas-<alias en minúsculas>`, que solo tiene `Read`, `Glob` y las herramientas `test_connection`, `get_task_history` y `get_task_log` del servidor de ese tenant: no puede lanzar `run_task_chain` ni tocar usuarios de base de datos. Se genera en `%USERPROFILE%\.claude\agents\` a partir de `${CLAUDE_PLUGIN_ROOT}/plantillas/agentes/vigilante-cargas.md` (un agente de plugin no puede filtrar herramientas de un servidor cuyo nombre cambia según el tenant; por eso se crea uno por tenant). **En modo ejecutar, esta sesión no llama a ninguna herramienta del tenant:** todo pasa por el agente.

Workspace: `C:\Claude\tenants` (o el directorio de trabajo, si tiene `CLAUDE.md` y carpetas de tenant). Configuración de cada tenant: `<workspace>\<ALIAS>\vigilante\config.json`. Informes: `<workspace>\<ALIAS>\vigilante\informes\`.

**Requisito:** el plugin **`sap-bdc-datos`** y el tenant conectado por MCP. El historial de cargas sale de su herramienta `get_task_history`. Si no está instalado (no existe ninguna herramienta `*sap-datasphere*get_task_history`), explícalo y para: se instala volviendo a ejecutar `instalar.cmd` y contestando S, y después `/sap-bdc-datos:configurar`.

Servidor MCP de cada tenant (herramientas `get_task_history` y `test_connection`):
- Tenant de cliente: prefijo `mcp__sap-datasphere-<alias en minúsculas>__` (registrado con `/sap-bdc-datos:conectar`).

## Modo configurar (sin argumentos o `configurar`)
1. **Tenant:** lista las carpetas del workspace con `tenant.cmd` (salvo `_plantilla`) y marca cuáles tienen servidor MCP conectado (busca sus herramientas con ToolSearch). **Pregunta en qué tenant activarlo** (AskUserQuestion; una pregunta por tenant si quiere varios). Si el elegido no tiene MCP, para y propone `/sap-bdc-datos:configurar` y `/sap-bdc-datos:conectar <alias>`.
2. **Espacios y objetos:** con el CLI (solo lectura, `--host` del `tenant.cmd`) lista los espacios y, en cada espacio que el usuario quiera vigilar, `datasphere objects task-chains list` y `datasphere objects replication-flows list` con `--top 200`. Si falla por sesión caducada, busca `task-chains.json` y `replication-flows.json` en la copia devuelta por `${CLAUDE_PLUGIN_ROOT}/referencias/gestionar_inventario.py actual <espacio>` y pide a la persona que ejecute `login.cmd` para refrescarlos más adelante. Propón vigilar todas las task chains y los replication flows **de delta** (los `_HIST`/cargas iniciales que ya terminaron no hace falta) y deja que quite o añada.
3. **Horario y avisos** (AskUserQuestion): días y hora (por defecto, lunes a viernes a las 8:00, después de las cargas nocturnas); ventana revisada (por defecto, últimas 24 h; los lunes, 72 h); aviso en el escritorio solo si hay fallos o retrasos (por defecto) o siempre.
4. **Guarda** `config.json` (sin credenciales):
   ```json
   {"alias": "<ALIAS>", "prefijo_mcp": "<prefijo>", "host": "<DSP_HOST>",
    "espacios": {"<ESPACIO>": {"task_chains": ["..."], "replication_flows": ["..."]}},
    "ventana_horas": 24, "ventana_horas_lunes": 72, "factor_lenta": 2.0,
    "aviso": "solo_fallos", "cron": "0 8 * * 1-5", "creado": "<fecha>"}
   ```
5. **Agente de solo lectura:** lee la plantilla `${CLAUDE_PLUGIN_ROOT}/plantillas/agentes/vigilante-cargas.md`, sustituye `__ALIAS__` por el alias, `__ALIAS_MIN__` por el alias en minúsculas y `__PREFIJO__` por `prefijo_mcp`, y guárdala como `%USERPROFILE%\.claude\agents\vigilante-cargas-<alias en minúsculas>.md` (si existe, sustitúyela). Comprueba que en la línea `tools:` quedan exactamente `Read, Glob` y las tres herramientas del prefijo. Explica que el agente se carga en las sesiones nuevas (la tarea programada siempre abre una).
6. **Programa** la tarea con `mcp__scheduled-tasks__create_scheduled_task`:
   - `taskId`: `vigilante-cargas-<alias en minúsculas>`; `title`: `Vigilante de cargas <ALIAS>`; `cronExpression`: la elegida.
   - `prompt` (autocontenido): *«Vigilante de cargas del tenant <ALIAS> de SAP Datasphere. Usa la skill sap-bdc:vigilante con los argumentos `ejecutar <ALIAS>`. Configuración: <workspace>\<ALIAS>\vigilante\config.json. Solo lectura: no ejecutes ni modifiques nada en el tenant. Escribe el informe en <workspace>\<ALIAS>\vigilante\informes\ y avisa con PushNotification según la configuración.»*
   - Si ya existe una tarea con ese `taskId`, ofrece actualizarla (`update_scheduled_task`) en vez de crear otra.
7. Explica que la tarea corre **mientras la app de Claude está abierta** (si estaba cerrada, se ejecuta al abrirla), y ofrece una primera ejecución ahora (`run_scheduled_task`).

## Actualizar un agente existente (`actualizar-agente <ALIAS>`)

Lee la configuración local del alias y comprueba que coincide con el directorio, que el alias solo contiene letras ASCII, números o guiones y que su prefijo corresponde al MCP exacto de ese alias. Si es válida, aplica solo el paso 5 de «configurar» y avisa que el agente se carga en una sesión nueva. Conserva la configuración y la tarea programada. Este modo no consulta SAP.

## Modo ejecutar (`ejecutar <ALIAS>`)
1. Lee `config.json`. Si no existe, di que hay que configurarlo con `/sap-bdc:vigilante` y para.
2. Comprueba que existe `%USERPROFILE%\.claude\agents\vigilante-cargas-<alias en minúsculas>.md` y que el número de `plantilla-vigilante:` coincide con el de la plantilla del plugin. **Si no existe**, no hagas la revisión con tus propias herramientas: escribe un informe que diga «falta el agente de solo lectura: ejecuta `/sap-bdc:vigilante configurar`», avisa siempre y para. Si la plantilla es anterior, conserva su resultado y señala cómo actualizarla con `/sap-bdc:vigilante actualizar-agente <ALIAS>`. Marca «Sin evidencia» si falta la última OK.
3. Lanza el agente `vigilante-cargas-<alias en minúsculas>` (herramienta Agent) con la ruta de `config.json` y la fecha y hora actuales en Madrid. Él comprueba la conexión, consulta el historial y clasifica cada objeto (fallo, lenta, en curso larga, sin ejecución, OK). Si el agente no está disponible en esta sesión, trátalo como en el paso 2 (falta el agente).
4. Si devuelve «SIN CONEXIÓN», el informe dice «sin conexión» con el error y se avisa siempre.
5. **Informe** en `<workspace>\<ALIAS>\vigilante\informes\cargas_<AAAA-MM-DD>.md` (si ya existe, añade `_<HHMM>`):
   ```
   # Cargas <ALIAS> — <fecha> (ventana <N> h)
   <impacto y recuento, resumen de incidencias con última carga OK y tabla de ocho columnas con iconos en Estado, sin la línea AVISO>
   *Revisión: agente vigilante-cargas-<alias> (solo lectura).*
   ```
6. **Aviso:** si hay fallos, lentas, en curso largas, sin ejecución, sin conexión o falta el agente (o si `aviso` = `siempre`), llama a `PushNotification` con la línea `AVISO` del agente (menos de 200 caracteres), por ejemplo: *«UB-DSP: Carga_IECI_PRM01 FALLÓ 07:10 (4h20, normal 2h). Informe en vigilante\informes»*.
7. Termina con un resumen de 2 o 3 líneas (es lo que se ve en el historial de la tarea).

## Modo estado (`estado`)
Lista las tareas `vigilante-cargas-*` con `mcp__scheduled-tasks__list_scheduled_tasks` (próxima y última ejecución) y, para cada una, el último informe de su carpeta. Para pausar o quitar una, usa `update_scheduled_task` (con `enabled: false`) con el OK de la persona.
