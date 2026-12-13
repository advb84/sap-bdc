# Guía de comandos de SAP BDC para Claude Code

Describe las funciones disponibles en SAP BDC 2.0.1-rc.10.

## Dónde escribirlos

- Los comandos `/sap-bdc:…` y `/sap-bdc-datos:…` se escriben en el chat de Claude Code. Abre la sesión desde tu workspace habitual, por ejemplo `C:\Claude\tenants`.
- Los comandos con `python`, `datasphere` o `.\actualizar.ps1` se ejecutan en PowerShell. Sustituye los valores entre `< >`, sin incluir esos signos.
- Para evitar confusiones, indica el alias del tenant y el **nombre técnico** del espacio cuando la tarea consulte SAP.

## 1. Preparar el entorno

| En Claude Code | Para qué sirve |
|---|---|
| `/sap-bdc:init` | Prepara el workspace local. Úsalo al empezar con un workspace nuevo. |
| `/sap-bdc:datasphere` | Entrada para dar de alta un tenant, diseñar, revisar o modificar objetos. Describe el encargo en lenguaje normal. |
| `/sap-bdc-datos:configurar` | Prepara o repara el entorno Python y el servidor MCP del plugin de datos. |
| `/sap-bdc-datos:conectar UB-DSP` | Registra el servidor MCP para ese alias. Las credenciales se introducen cuando el script las solicita en la terminal. |
| `/reload-plugins` | Recarga los plugins. También puedes abrir una sesión nueva tras una instalación o cambio de configuración. |

**Ejemplo de comprobación:** «Ejecuta `test_connection` de UB-DSP y verifica que el host coincide con su `tenant.cmd`». Es una petición a Claude, no un comando con barra. El login del CLI se hace con `scripts\login.cmd` dentro de la carpeta de cada tenant, separado de la conexión MCP.

## 2. Inventario, revisión y documentación

| En Claude Code | Qué hace |
|---|---|
| `/sap-bdc:inventario UB-DSP CONTROL_PRESUP_DESA` | Resume la última copia local del espacio. Si falta un ámbito claro, pregunta. |
| `/sap-bdc:inventario actualizar UB-DSP CONTROL_PRESUP_DESA` | Lee metadatos de SAP por CLI y guarda una copia local fechada. |
| `/sap-bdc:inventario cambios UB-DSP CONTROL_PRESUP_DESA` | Compara las dos últimas copias completas y muestra altas, bajas y modificaciones del inventario. |
| `/sap-bdc:limpieza` | Audita el inventario y los CSN locales por espacio y genera un informe. |
| `/sap-bdc:revisor UB-DSP` | Pide el espacio y el desarrollo. Puedes pasar directamente la ruta de una carpeta de desarrollo con los CSN. |
| `/sap-bdc:documentador UB-DSP 3VR_FM_GRUPO_VINCULACION` | Documenta el objeto o su linaje. Si faltan definiciones puede leerlas por CLI. Para Word, pide formato y confirma si quieres también PDF. |
| `/sap-bdc:fuentes-afo` | Inspecciona un libro o carpeta de AFO. Puedes añadir la ruta. Identifica fuentes sin abrir Excel. |
| `/sap-bdc:datasphere` | Pide un plan, una modificación o una validación. Para un objeto existente, la definición exportada es la referencia principal. |

**Peticiones listas para usar**

- «En UB-DSP, espacio CONTROL_PRESUP_DESA, comprueba si esta vista figura en el inventario local».
- «Revisa estos CSN y guarda el informe local. Haz una segunda revisión solo de lo que cambió».
- «Documenta solo el linaje de esta vista y usa los CSN locales». Si solo quieres cambiar el Word de una entrega, pide regenerarlo desde el `spec.json` vigente.
- «Compara esta vista con su definición actual. Prepara el diff y espera mi OK antes de actualizar».

## 3. Vigilante de cargas

| En Claude Code | Qué hace |
|---|---|
| `/sap-bdc:vigilante configurar` | Elige tenant, espacios, cargas, horario y avisos. Prepara el agente local y la tarea programada si la app ofrece esa función. |
| `/sap-bdc:vigilante ejecutar UB-DSP` | Revisa ahora la configuración de ese alias y guarda el informe local. |
| `/sap-bdc:vigilante actualizar-agente <ALIAS>` | Actualiza el formato de un vigilante existente usando su configuración local. |
| `/sap-bdc:vigilante estado` | Muestra las tareas del vigilante y los informes recientes. |

El informe muestra primero el impacto y la última carga OK de cada incidencia. La tabla conserva Espacio, Objeto, Tipo, Estado, Inicio, Duración, Normal y logId. Los iconos acompañan el texto de Estado y las incidencias aparecen antes que las cargas OK. Usa el historial disponible, incluso las ejecuciones anteriores a la ventana. «Sin evidencia» indica que el historial no permite acreditar una carga completada. El vigilante consulta la conexión y el historial de cargas. Para configurarlo se necesita `sap-bdc-datos` y el MCP del tenant conectado. La programación depende de la app de Claude. Los informes quedan en `<workspace>\<ALIAS>\vigilante\informes\`. Para pausar un vigilante, indica el alias y pide a Claude que desactive su tarea.

### Qué agentes verás

| Agente | Cómo se usa |
|---|---|
| `revisor-csn` | Lo llama la skill `revisor` para evaluar definiciones locales. |
| `limpieza-objetos` | Interpreta el informe de limpieza cuando el resumen requiere contexto adicional. |
| `documentador-dsp` | Lo llama `documentador` para analizar el alcance y preparar el contenido del informe. |
| `vigilante-cargas-<alias>` | Se genera al configurar el vigilante y se carga en sesiones nuevas. Su alcance es el tenant configurado. |

El **perfil MCP de auditoría** es un ajuste por tenant, no un comando de chat. Actívalo con `set DSP_MCP_PROFILE=auditoria` en su `tenant.cmd` y una sesión nueva con el parche aplicado. Limita las llamadas del servidor MCP a su lista de lectura. Los permisos del CLI se gestionan por separado.

## 4. Comandos de PowerShell

| Comando | Uso |
|---|---|
| `.\instalar.cmd` | Instala o actualiza desde la carpeta que descomprimiste. |
| `.\actualizar.ps1` | Consulta qué versión estable está publicada. |
| `.\actualizar.ps1 -Instalar` | Instala la estable publicada. |
| `.\actualizar.ps1 -Version <version-publicada> -Instalar` | Instala la versión indicada de forma explícita. |
| `.\actualizar.ps1 -Version 2.0.0 -Instalar -PermitirRetroceso` | Vuelve a 2.0.0 desde una candidata posterior. |
| `claude plugin list --json` | Comprueba qué plugins y versiones están registrados. |
| `claude plugin marketplace list --json` | Comprueba el catálogo registrado. |
| `datasphere --version` | Muestra la versión del CLI instalado. |
| `datasphere objects --help` | Muestra las familias que anuncia el CLI. No consulta SAP. |
| `datasphere objects views --help` | Muestra los comandos de vistas. Cambia `views` por la familia que necesites. |
| `datasphere objects views read --help` | Muestra las opciones exactas para exportar una vista. |
| `datasphere spaces list --host <HOST>` | Lista los espacios accesibles en el host indicado. Es una lectura real. |
| `datasphere objects views list --space <ESPACIO> --host <HOST>` | Lista vistas de ese espacio en SAP. |

Puedes consultar el catálogo local indicando la familia que necesitas.

```powershell
$ref = 'C:\Claude\plugins\sap-bdc\plugins\sap-bdc\referencias'
python "$ref\capacidades_cli.py"
python "$ref\capacidades_cli.py" er-models
```

El catálogo indica operaciones anunciadas, no permisos ni validación de un subtipo. Para crear, actualizar, borrar, desplegar o ejecutar una cadena, identifica antes el **tenant, espacio, objeto y acción** y confirma el plan. Revisar una definición, vigilar una carga o consultar un inventario local no autoriza una escritura en SAP.

## 5. Auditoría, replicación y limpieza

### Perfil MCP de auditoría

En el tenant elegido, usa `set DSP_MCP_PROFILE=auditoria` en su `tenant.cmd`. Instala también el plugin de datos, aplica el parche con `/sap-bdc-datos:configurar` si falta y abre una sesión nueva.

Permite consultar conexión, metadatos, definiciones e historial. MCP rechaza acciones fuera de su catálogo de lectura antes de enviarlas a SAP. Los permisos del CLI se gestionan por separado.

### Catálogo del CLI y objetos sin ejemplo

Consulta la ayuda del CLI o la ficha local con `capacidades_cli.py <familia>`. El catálogo guarda las operaciones anunciadas por versión e instalación del CLI.

Para modificar un objeto, parte de su exportación `read` y revisa el diff. Para uno nuevo, usa una referencia del mismo subtipo, una exportación autorizada o una especificación oficial suficiente. Si falta el formato, avanza con el diseño y señala qué evidencia necesitas.

### Referencias de replicación

En las referencias CSN hay dos ejemplos sintéticos para adaptar: `ejemplo_replication_flow_odp_delta.json` y `ejemplo_tabla_local_particiones.json`. Cubren carga inicial y delta ODP con captura de cambios y particiones por rango.

Verifica el conector, las claves y los rangos del destino real. Los ejemplos pasaron el validador local. Su ejecución en SAP requiere validación en el tenant elegido y aprobación.

### Limpieza por tenant y espacio

Escribe `/sap-bdc:limpieza` e indica alias y espacio. Incluye otros espacios del mismo tenant si quieres comprobar dependencias en ambos sentidos. Indica qué consumidores externos, como SAC o AFO, siguen pendientes.

Python reutiliza el inventario y los CSN locales identificables. Si encuentra copias conflictivas, pide evidencia para elegir. Lee el resumen antes de abrir definiciones y evita repetir lecturas.

Claude propone solo las definiciones faltantes que aportan evidencia, en lotes de hasta 20. Presenta tenant, host, espacio, tipo y objetos. Espera tu OK por lote antes de usar `read`. Si cambia el alcance, pide otro OK. La limpieza analiza y recomienda en modo lectura.

Abre primero `resumen.md`. Muestra cobertura y acciones. Usa `inventario.csv` para el detalle. Distingue errores estructurales, objetos sin desplegar y desplegados sin consumidores detectados. Un estado desconocido queda pendiente. La ausencia de referencias observadas por sí sola no acredita desuso.

[Índice de referencias CSN](../plugins/sap-bdc/referencias/csn/README.md)

## Consultar el detalle de una carga fallida

Usa `get_task_log` en el MCP de Datasphere con el espacio técnico, el `log_id` y `detail_level=extended`. Si la cadena tiene un paso fallido, repite la consulta con el ID del paso para ver el mensaje de error. Contrasta el historial de los objetos para identificar su última ejecución completada. Las consultas son de solo lectura.

Si un MCP antiguo devuelve `unexpected keyword argument 'headers'`, actualiza el plugin de datos, aplica su parche y abre una sesión nueva. También puedes obtener el detalle con `datasphere tasks logs get-extended` usando el host del tenant, el espacio y el ID del log.

## SAP Analytics Cloud (SAC)

Usa `/sap-bdc-datos:conectar-sac` para configurar un tenant y buscar historias y modelos visibles en modo de lectura. Consulta la [configuración paso a paso](piloto-sac.md).

SAC devuelve los IDs de los modelos que puede mostrar. El campo `conexion_remota_visible` indica si SAC aporta metadatos de conexión. Para confirmar un consumidor de Datasphere, verifica el espacio y el objeto de origen.

El conector de copia se activa con `-HabilitarCopia`. Pide a Claude la historia de origen y carpeta de destino. Confirma la operación en la ventana local de Windows. Consulta los [requisitos de copia](piloto-sac.md#copiar-una-historia-con-aprobación).
