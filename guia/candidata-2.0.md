# Candidata SAP BDC 2.0

Base de comparación y rollback: `dc9ea84` (77 archivos, `sap-bdc` 1.9.0 y `sap-bdc-datos` 1.4.0). Candidata actual: `sap-bdc` 2.0.0-rc.6 con `sap-bdc-datos` 1.5.0-rc.2.

## Cambios de RC6 desde RC5

- La evidencia SQL incluye las funciones de agregación declaradas y, cuando se pueden extraer de forma acotada, las condiciones WHERE del SELECT estructurado y del SQL del editor. Los filtros complejos, de ramas múltiples, demasiado largos o con posibles datos sensibles quedan señalados para revisión puntual.
- El documentador responde a una petición exclusivamente estructural de linaje con el resumen local. La documentación técnico-funcional, la evaluación de buenas prácticas y la generación de documentos mantienen su flujo.
- El paquete consolida la carga selectiva y los resúmenes deterministas de inventario, CSN, linaje, AFO y antecedentes, con revisión local por huellas y evidencia por familia.

El cierre de las fases 2 y 3 se refiere a carga de contexto y procesamiento determinista local. La equivalencia SQL general, las conexiones reales, la regresión contra SAP y el rollback completo quedan en validación. Los datos no respaldan un porcentaje de ahorro global.

## Cambios de RC5 desde RC4

El revisor recibe una sola salida del validador para tres familias. En SQL incluye los orígenes y las diferencias entre la proyección y los elementos del CSN. Para task chains verifica los extremos estructurales y distingue destinos con evidencia local compatible, evidencia ambigua, tipos discrepantes y referencias ausentes. Para flujos de réplica incluye tipos de conexión, modo de carga, orígenes y destinos declarados, `truncate` y la marca de solo lectura.

La evidencia se obtiene de los CSN del desarrollo, sus referencias directas y un inventario local del mismo espacio cuando se indica expresamente. No certifica el estado actual en SAP, la equivalencia del texto SQL con el CSN ni la semántica que requiera revisar mapeos o datos. La publicación se validó offline. No se hicieron nuevas corridas comparativas de tokens con Claude.

## Cambios de RC4 desde RC3

- Revisión CSN: el validador aporta recuentos, patrón, exposición declarada, medidas y coincidencias exactas con ejemplos. Las huellas de revisión permiten acotar una segunda pasada y distinguen la geometría de los cambios en enlaces, lógica o referencias.
- Documentación: resumen local de linaje, con las dependencias ambiguas o faltantes visibles y lectura puntual del CSN para comprobar semántica y buenas prácticas.
- AFO: resumen agrupado y acotado para Claude, con los archivos de detalle disponibles.
- Historial MCP: respuesta compacta opcional, que conserva las ejecuciones y los campos utilizados para clasificarlas. Las llamadas sin la opción conservan la respuesta previa. Los agentes de vigilancia ya generados necesitan actualizar su plantilla para pedir el formato compacto.
- Inventario: conserva el flujo bajo demanda y compacto de RC3.

Esta entrega agrupó las mejoras de contexto y sus pruebas deterministas. No se hicieron nuevas corridas comparativas con el modelo para publicar la RC4. Las mediciones anteriores documentan casos concretos. Quedan la validación del ahorro en tareas representativas y las pruebas de integración SAP con autorización.

## Cambios de RC3 desde RC2

- `/sap-bdc:inventario` permite consultar, actualizar y comparar por tenant y espacio. La actualización pagina por CLI y publica una copia local fechada tras completar los nueve tipos. Conserva la anterior si falla una página.
- Python resume las exportaciones y devuelve antecedentes pertinentes. Se eliminó la importación automática de las reglas completas de la plantilla del workspace. La migración de un workspace existente se hace aparte y conserva sus notas.
- El validador comprueba extremos de enlaces en task chains v2 y admite un nombre de objeto interno explícito para exportaciones con el archivo adaptado a Windows.
- El documentador resuelve las referencias desde la ruta activa del plugin y el listado de consumidores pagina por CLI.

La prueba de actualización del inventario utiliza respuestas simuladas del CLI. Queda usar un tenant autorizado para validar el flujo completo, además de las comprobaciones SAP y el rollback completo pendientes de RC2.

## Cambios de RC2 desde RC1

- El generador distribuye ramas y enlaces según el grafo y el tamaño de los símbolos. También puede reordenar una copia de una vista exportada. El validador CSN comprueba el JSON del diagrama y las referencias de sus enlaces.
- El revisor acota las búsquedas y las lecturas de ejemplos según el objeto.
- El plugin incluye un flujo y un generador local para cadenas de persistencia con tareas previas. La reutilización de un paso de snapshot requiere una referencia real compatible. El horario nativo se activa aparte y con autorización.

La RC2 está destinada a validación. La comprobación visual en el editor de los diagramas redistribuidos, las pruebas de snapshot y horario en SAP, el rollback completo en Claude Code y la validación del ahorro en inventario siguen pendientes.

## Auditoría y alcance

| Hallazgo en 1.9.0 | Cambio en la candidata |
|---|---|
| Lectura inicial del fichero de reglas completo, todos los documentos del tenant y todos los README previos del espacio | Reglas obligatorias por defecto y lectura adicional por operación. Antecedentes localizados por objeto, dependencia o proceso. |
| Revisor anclado a una instalación concreta y estructura asumida como `definitions` | El llamador pasa la ruta de referencias activa. El validador local reconoce los contenedores de los ejemplos y el agente conserva la revisión semántica. |
| El registro MCP de cliente omitía el workspace personalizado y podía anunciar éxito pese a un fallo del CLI | Registro con workspace resuelto, confirmación de sustitución y comprobación del código de salida. El lanzador exige alias simple y URLs HTTPS antes de leer la credencial. |
| El flujo de validación incluía ejecutar task chains después de crearlas | El OK de la persona debe cubrir la ejecución, además de cualquier alta o modificación. |
| El instalador podía presentar una actualización fallida como correcta | Comprueba los códigos de salida de las actualizaciones de plugins, marketplace y parche MCP. |

El CLI conserva el host explícito en cada operación SAP. El MCP conserva la verificación del host activo y el perfil `lean` por defecto. El vigilante conserva sus herramientas de lectura por tenant. El parche de compatibilidad del MCP sigue dependiendo de la estructura del paquete instalado. Su ejecución, la carga efectiva de herramientas, los permisos reales del OAuth y el aislamiento entre dos tenants quedan pendientes de una prueba controlada.

## Línea base y medición

Medición estática de `referencias/reglas.md` con saltos LF y UTF-8. La base pide leer el archivo completo, con 11.563 caracteres y 11.818 bytes. La candidata pide dos secciones al iniciar, con 2.785 caracteres y 2.811 bytes. Si el caso requiere CLI, su sección eleva el total a 3.884 caracteres y 3.917 bytes. La medición excluye las skills y los documentos que el agente selecciona según el caso. Los recuentos de tokens, el coste y el ahorro por sesión siguen pendientes.

Para comparar sesiones, usa la misma petición, modelo, configuración de MCP y copia de los mismos archivos, con una sesión nueva por repetición. Registra lecturas y bytes por fichero, llamadas de herramientas, tokens de entrada y salida si Claude los expone, tiempo, resultado y confirmaciones. Compara por separado un inventario, una revisión y un desarrollo. Conserva la transcripción sin secretos ni datos SAP y reporta la variación entre repeticiones. Ejecuta las pruebas locales con `python -B -m unittest discover -s tests -v`.

## Benchmark posterior de Grupo de Vinculación

Usa los artefactos de 1.9.0 cuando termine ese desarrollo y se disponga de la especificación original. La secuencia disponible es A `FMCECVGRP` → B `FMCECGADDRS` → C `V_FMBS_BO`. La clave de comparación es `FUNDSCTR,CMMTITEM,MEASURE,FISCYEAR,FUND`. Comprueba alcance y joins, cardinalidad de `CVRGRP` de cero o uno por clave, conservación de filas e importes, conservación de `FUND` vacío y bloqueo de conflictos. Repite con casos de coincidencia, ausencia de grupo, fondo vacío y conflicto. Usa los mismos casos en ambas versiones y registra las filas e importes antes y después. Confirma en el documento original el alcance, las reglas de correspondencia y el tratamiento de conflictos antes de cerrar la aceptación.

## Actualización y vuelta a la versión anterior

1. Cierra las sesiones de prueba y prepara dos ZIP desde Git, uno del commit candidato aprobado y otro de `dc9ea84` mediante `git archive -o <archivo.zip> <commit>`. Guarda fuera de la carpeta destino cualquier archivo propio que se haya guardado dentro del marketplace. `instalar.cmd` sincroniza esa carpeta en modo espejo.
2. En un entorno de prueba aislado, extrae el ZIP candidato, ejecuta `instalar.cmd` con el destino del marketplace de prueba y abre una sesión nueva. Verifica las versiones y las skills cargadas. Para MCP de cliente revisa el workspace de su registro y, con autorización de lectura de SAP, valida `test_connection`, host, modo real y perfil. Valida primero en un espacio de pruebas cualquier operación de escritura que la persona autorice.
3. Si se requiere rollback, cierra las sesiones, extrae el ZIP de `dc9ea84` y ejecuta su `instalar.cmd` contra el mismo destino de prueba. Si Claude conserva la versión posterior, desinstala los plugins candidatos de ese entorno y vuelve a instalar sus versiones desde el marketplace local ya restaurado. Comprueba las versiones activas en otra sesión nueva.
4. Los registros de MCP de cliente son independientes de la versión del plugin. Si alguno se sustituyó, restaura su registro previo o vuelve a registrarlo con la versión restaurada. La versión antigua de `conectar_tenant.ps1` registra el workspace por defecto. Verifica los argumentos del registro antes de reanudar consultas. Conserva las credenciales en el almacén del sistema.

La actualización y el rollback descritos requieren una prueba completa en Claude Code antes de distribuir la candidata al equipo.

## Comparación offline 1.9.0 frente a la candidata · 1 de diciembre de 2026

Se usaron sesiones nuevas de Claude Code con Sonnet 5.5, las mismas entradas y el mismo encargo por par. Inventario sintético con dos exportaciones y cinco README de antecedentes. Revisión SQL y revisión de modelo analítico a partir de los ejemplos del repositorio, con el CSN origen incluido en el caso analítico. Se usaron únicamente herramientas de lectura. La comparación cubre el seguimiento de las instrucciones y el contexto leído, y deja fuera la ejecución del validador, las llamadas a SAP y el comportamiento real del CLI o MCP. Los tokens de entrada incluyen lectura y creación de caché. Los valores no se interpretan como coste facturado.

La primera ronda válida procesó 185.121 tokens de entrada con 1.9.0 y 211.751 con la candidata (14,4 % más). Se observaron búsquedas amplias en el directorio de referencias y lecturas de ejemplos mayores de lo necesario. Se ajustaron las instrucciones del revisor y se repitieron los tres pares.

| Caso | Entrada 1.9.0 | Entrada candidata ajustada | Variación | Llamadas de lectura y búsqueda |
|---|---:|---:|---:|---|
| Inventario | 36.664 | 46.051 | +25,6 % | 7 → 8 |
| Vista SQL | 46.090 | 38.647 | −16,1 % | 6 → 5 |
| Modelo analítico | 102.440 | 88.378 | −13,7 % | 9 → 7 |
| Total de la ronda | 185.194 | 173.076 | −6,5 % | 22 → 20 |

Ambas versiones identificaron el inventario y el antecedente pertinente. La candidata leyó 15 líneas de reglas en lugar del archivo completo, pero la búsqueda previa de encabezados añadió una llamada y el caso consumió más entrada agregada. Las revisiones coincidieron en el veredicto general. El ejemplo analítico contiene 30 atributos de tipo FactSourceAttribute y seis medidas, verificados contando sus entradas en el CSN. La candidata informó esos valores. La base indicó 31 atributos en ambas rondas.

Pendientes para cerrar la validación de carga de contexto: reducir el coste del inventario y asegurar que la revisión corta conserva evidencia de haber aplicado las reglas obligatorias y la nomenclatura pertinente. En la segunda ronda la candidata declaró que no abrió reglas.md en los dos casos de revisión. Los tres pares constituyen una primera comparación y no estiman el ahorro global del plugin.

### Carga inicial del workspace

Después de publicar RC2 se detectó una importación de `referencias/reglas.md` en la plantilla de `CLAUDE.md`. Al cargar el workspace, la importación incorporaba la referencia completa aunque la skill seleccionara después solo algunas secciones. En la rama de trabajo, la plantilla nueva remite a la skill y conserva las reglas básicas. Los workspaces existentes se migran aparte para preservar las notas y reglas propias. Falta repetir el inventario en una sesión nueva con un workspace migrado antes de cerrar la fase 2.

### Reglas operativas en dos tenants

Se probó el mismo encargo offline en un workspace con dos tenants ficticios, ambos en el espacio CONTROL y con inventarios y convenciones distintas. Las tres sesiones separaron los objetos, antecedentes y convenciones de FI y CO. La referencia completa importada desde el workspace registró 51.412 tokens de entrada. La plantilla selectiva por sí sola registró 40.069, pero esa sesión abrió por su cuenta una copia completa de las reglas. Con una ruta explícita al archivo de reglas operativas, Claude leyó ese archivo corto y no abrió la referencia completa. Esa ejecución registró 51.851 tokens de entrada. Los recuentos incluyen caché. Los tres resultados coincidieron en la asignación del tenant y sus objetos. Las trazas muestran que las tres sesiones abrieron README ajenos al objeto, pese a que no los usaron en su respuesta.

Esta prueba muestra separación de contexto y nomenclatura, y que se puede cargar la referencia obligatoria mediante una sola lectura. No prueba aislamiento de conexiones reales ni un ahorro repetible en inventario. Queda por acotar el descubrimiento de los antecedentes, repetir las revisiones de vista SQL y modelo analítico con el archivo obligatorio, y extender la comparación a más familias de objetos.

### Revisión offline de task chains

Se compararon los commits `dc9ea84` y `6e48d5d` con Sonnet 5.5, el mismo encargo y herramientas de solo lectura. El caso constaba de la cadena de ejemplo, su vista destino y una copia de control con un enlace a un ID de nodo inexistente y un objeto destino sin evidencia local. Ambas versiones detectaron los dos problemas del control y distinguieron la evidencia local del estado real de despliegue. La 1.9.0 registró 38.005 tokens de entrada y 2.882 de salida. La candidata registró 38.863 de entrada (+2,3 %) y 3.370 de salida. Ambas realizaron seis llamadas de lectura y búsqueda. Los valores incluyen caché. Se descartó la primera ejecución porque la base no pudo abrir sus instrucciones.

El validador Python de la candidata detectó cero errores en ambos ficheros, incluido el control. La comprobación de los extremos de enlaces de task chain sigue siendo manual. Durante la inspección de la siguiente familia se identificó otro caso: el ejemplo de replication flow de un data product contiene dos puntos en su nombre de objeto, que Windows no admite en un nombre de fichero. El validador rechaza la copia con el nombre adaptado a Windows. Conviene tratar expresamente esos nombres antes de usar esa familia como prueba de cobertura.

## Cierre de auditoría

Consulta el [informe de cierre de la fase 1](auditoria-fase-1.md) para el inventario de las ocho skills, los seis casos comparados y el traspaso de hallazgos a las fases siguientes.

## Inventario exportado con resumen local

En la rama posterior a RC2, el flujo de inventario usa `resumir_inventario.py` para contar objetos por tipo, distinguir exportaciones ausentes de listas vacías y buscar antecedentes por nombre técnico dentro del espacio. El modelo recibe un resumen pequeño y abre las fuentes completas solo si necesita más detalle. El resumen no confirma que la exportación esté completa o actualizada en SAP.

En el caso sintético de inventario con Sonnet 5.5, la repetición con 1.9.0 registró 48.717 tokens de entrada y 1.680 de salida en ocho búsquedas o lecturas. El flujo con resumen registró 33.529 de entrada y 1.117 de salida en cuatro llamadas (−31,2 % de entrada). En ambas sesiones se usó el mismo encargo y archivos fuente. El resumen se generó con Python por fuera de Claude y se entregó como archivo local; esta medición cubre el trabajo del modelo, no una invocación de Python iniciada por Claude. Ambas identificaron los dos tipos, la vista y su antecedente, y distinguieron la evidencia documental del estado real en SAP. Los tokens incluyen caché. Es una medición puntual y la base de esta ronda se debe comparar con su pareja actual, dado que los totales varían entre sesiones.

Como comprobación adicional, sobre un inventario local ya exportado de nueve tipos, el script resumió 22.787 bytes de JSON en 969 bytes de salida sin consultar SAP. Es una reducción de datos presentados al modelo para el caso de conteos y muestras, y no una medición de tokens de sesión.

En una prueba posterior de integración controlada, Claude leyó la skill, ejecutó el script de resumen desde una copia local con un único comando permitido y respondió con sus resultados. No abrió los JSON originales, no usó MCP y no solicitó una conexión a SAP. Registró 36.512 tokens de entrada. Esta ejecución no se suma ni sustituye la comparación pareada anterior. La traza no contiene una lectura explícita de reglas-operativas.md. El ensayo confirma que la invocación del resumen funciona y deja pendiente comprobar la carga de las reglas y la ruta normal del script en la instalación del equipo.

## Seguimiento de fase 2 con RC3

Repetimos tres casos offline con Sonnet 5.5, las mismas entradas y el mismo encargo por par, comparando `dc9ea84` y la RC3 publicada en `1292e51`. Los tokens de entrada incluyen caché. Los casos guiaron al modelo con las funciones de revisión y documentación, con herramientas de solo lectura y sin ejecutar el validador desde Claude.

| Caso | Entrada 1.9.0 | Entrada RC3 | Variación | Evidencia |
|---|---:|---:|---:|---|
| Vista SQL | 83.460 | 95.331 | +14,2 % | RC3 leyó las reglas operativas y una parte del ejemplo. Ambos informes contaron 40 columnas, pero el CSN tiene 36. |
| Modelo analítico | 124.059 | 77.551 | −37,5 % | En la repetición acotada a los archivos exactos del caso, RC3 leyó las reglas operativas y verificó los mismos 30 atributos y 6 medidas. |
| Linaje | 51.036 | 90.127 | +76,6 % | RC3 leyó las buenas prácticas desde la copia activa del plugin y localizó el mismo origen sin exportar. Hizo ocho llamadas frente a siete. |

Se descartó la primera comparación del modelo analítico porque la 1.9.0 abrió archivos de casos vecinos. El caso repetido usó rutas explícitas. Son mediciones puntuales. La corrección de portabilidad del documentador se verificó en este caso y su coste de contexto sigue abierto.

Como corrección posterior a RC3, el revisor recibe los recuentos de elementos, columnas del SELECT y atributos y medidas de la capa de negocio calculados por Python en la misma lectura de la validación. Resta medir la revisión SQL y el linaje tras reducir lecturas repetidas, y verificar inventario actualizado en un entorno autorizado dentro de la fase correspondiente.

## Resumen local de linaje

El documentador puede usar `resumir_linaje.py` para reunir en una sola salida los objetos y relaciones visibles en los CSN. El índice distingue nombres ambiguos, conserva dependencias sin exportación y permite limitar el alcance por objeto raíz. Los flujos de réplica muestran sus extremos declarados y las task chains sus referencias a tareas. La revisión de buenas prácticas o de lógica detallada sigue consultando los fragmentos de CSN que aportan evidencia.

Una prueba offline con Sonnet 5.5 comparó el resumen estructural del mismo modelo en RC3 y la rama con el índice. La RC3 registró 56.900 tokens de entrada y siete llamadas. La rama con el resumen registró 38.495 tokens y seis llamadas (32,3 % menos de entrada), sin abrir los CSN desde Claude. En ambos casos se identificaron la vista Fact, el modelo analítico, sus 36 elementos y la fuente cuyo CSN faltaba. La salida local de Python ocupó 542 bytes frente a 41.700 bytes de los dos CSN. El resumen se precalculó para la sesión y la prueba no incluyó la generación de Word ni la evaluación completa de buenas prácticas.

## Medición de RC5 frente a RC4

Se ejecutó un par por caso con Sonnet 5.5 y las mismas entradas y peticiones. En las seis pasadas Claude invocó el validador una vez y trabajó solo con herramientas locales. Las cifras de entrada incluyen lectura y creación de caché.

| Caso | Entrada RC4 | Entrada RC5 | Variación | Llamadas RC4 → RC5 |
|---|---:|---:|---:|---:|
| Vista SQL | 76.182 | 25.295 | −66,8 % | 7 → 4 |
| Task chains | 62.628 | 41.845 | −33,2 % | 7 → 4 |
| Flujo de réplica | 43.420 | 41.691 | −4,0 % | 5 → 4 |
| Total de estos tres casos | 182.230 | 108.831 | −40,3 % | 19 → 12 |

La salida total pasó de 4.842 a 3.195 tokens (−34,0 %). RC5 resolvió las tres peticiones con las reglas operativas y el resumen del validador, sin abrir los CSN en Claude. En la cadena detectó el enlace roto y distinguió el destino comprobado en archivos del destino sin evidencia local. En réplica identificó todos los campos pedidos. En SQL coincidieron recuentos, origen, patrón y la existencia del WHERE. RC4 abrió el CSN y verificó la condición del filtro y que las seis agregaciones eran SUM. RC5 solo acreditó que había filtro y que todas las medidas tenían alguna agregación declarada. Por ello, el 66,8 % corresponde a esa revisión estructural con menor detalle semántico y no a una revisión SQL completa equivalente.

Una sola pasada por condición. La referencia es RC4, no v1.9.0. No se conectó con SAP y esta medición no estima el ahorro global ni el coste facturado.

### Los mismos tres casos frente a SAP BDC 1.9.0

Para comparar con `dc9ea84`, se repitieron los tres encargos con Sonnet 5.5 usando copias idénticas de los archivos fuente y se reutilizaron las tres pasadas de RC5. La base usó las reglas y la revisión manual disponibles en 1.9.0. La RC5 usó su validador. Los tokens de entrada incluyen caché.

| Caso | Entrada 1.9.0 | Entrada RC5 | Variación | Llamadas 1.9.0 → RC5 |
|---|---:|---:|---:|---:|
| Vista SQL | 53.946 | 25.295 | −53,1 % | 6 → 4 |
| Task chains | 54.915 | 41.845 | −23,8 % | 7 → 4 |
| Flujo de réplica | 79.782 | 41.691 | −47,7 % | 10 → 4 |
| Total de estos tres casos | 188.643 | 108.831 | −42,3 % | 23 → 12 |

La salida pasó de 6.511 a 3.195 tokens (−50,9 %). En la revisión SQL, 1.9.0 comprobó el texto exacto del filtro y las agregaciones SUM. RC5 acreditó la existencia del WHERE y que las seis medidas tenían una agregación declarada. En la cadena se detectaron los mismos problemas del control negativo y en réplica se cubrieron todos los campos pedidos. No se conectó con SAP. Este total corresponde a los tres encargos, con menor detalle semántico de SQL en RC5.

## Cierre local de las fases 2 y 3

**Fase 2, completada en el alcance local.** La plantilla de workspace mantiene las reglas básicas y la skill carga el archivo de reglas operativas directamente. La plantilla anterior se conserva como referencia en Git. La migración de workspaces existentes requiere aplicar el flujo documentado para preservar reglas y notas propias. Los flujos de inventario, revisión y documentación usan evidencia local acotada. Las pruebas comparativas verificaron el ahorro en encargos representativos, sin establecer una cifra global.

**Fase 3, completada en el alcance local.** Python cubre recuentos y antecedentes del inventario, linaje estructural, validación de CSN, evidencia de SQL, cadenas y flujos de réplica, comparación de segundas revisiones y resumen AFO. Se conservan las comprobaciones semánticas y las condiciones de aprobación antes de escritura. Los casos que el resumen no cubre se derivan a una lectura puntual.

**Prueba SQL de cierre.** En el mismo CSN y encargo con Sonnet 5.5, la RC6 confirmó 36 columnas, el filtro `Ledger = '0L'` en el SQL de texto y en el SELECT, y seis medidas con `SUM` declarado. Lo hizo leyendo reglas y ejecutando el validador una vez, sin abrir el CSN desde Claude. La entrada fue 25.444 tokens en RC6 frente a 53.946 en 1.9.0 (−52,8 %), incluidas lecturas y creación de caché. La RC5 registró 25.295 sin verificar el detalle del filtro ni la función de agregación. Se reutilizó la medición 1.9.0 y se ejecutó una sola pasada nueva. El caso no verifica la equivalencia del SQL completo, ni el origen o los datos en SAP.

Las fases 4 a 8 conservan las pruebas de conexiones y datos reales, la coordinación en el flujo instalado, la regresión integrada, el rollback completo y la aprobación de la versión estable. La RC6 es una candidata para validación.


## Candidata RC7 para validar la versión estable

| Fase | Entrega para el piloto | Validación de cierre |
|---|---|---|
| 4 · MCP y CLI | El lanzador admite el formato estándar de Windows con comillas y BOM, rechaza hosts ambiguos antes de cargar credenciales y mantiene la selección explícita de host. | Verificar MCP y CLI en ámbitos autorizados con una consulta de lectura pequeña y un inventario explícito. |
| 5 · Agentes | La revisión inicial comparte referencia e inventario con el validador. Tras una corrección, el flujo compara huellas y revisa cambios y dependientes según su alcance. | Comprobar en una sesión del plugin que el revisor acota una segunda pasada y que un error bloqueante conserva su efecto. |
| 6 · Regresión | 29 pruebas offline de validación, linaje, inventario, arranque MCP y revisión diferencial. | Comprobar en el editor una vista gráfica con joins y en local un CSN SQL, una cadena con persistencia de vista final y un flujo de réplica. |
| 7 · Actualización y rollback | Actualizador de PowerShell con comprobación de canal, versión y SHA-256. Instalación desde ZIP con retroceso explícito. | Verificar la versión registrada después de cada operación con un perfil aislado. |
| 8 · Publicación | ZIP y prerelease privada para probar la candidata. | Publicar la estable después del piloto y la aprobación expresa. |

En el piloto puede usarse cualquier modelo que cubra la función probada. Grupo de Vinculación es uno de los casos disponibles. Para el diagrama, comprobar legibilidad de ramas y joins, separación entre nodos, enlace a la salida y resolución de referencias antes del nodo de fórmula. Toda escritura en SAP conserva su confirmación. Las comprobaciones de tokens documentadas pertenecen a las versiones y encargos indicados en cada tabla.


## Cierre de la versión 2.0.0

- Inventario real por CLI en un espacio del piloto, con nueve tipos exportados y copia local aislada. La prueba solo hizo lecturas en SAP.
- El editor de Datasphere abrió y mostró las ramas y enlaces hasta la salida de una vista gráfica existente del piloto. La captura acredita el aspecto visible, no la equivalencia de datos ni el estado de despliegue.
- Actualización RC15 → RC16 y retroceso RC16 → RC15 del catálogo actual, en un perfil aislado de Claude Code, con ambos plugins habilitados.
- 35 pruebas offline. El ahorro de tokens disponible corresponde a los casos y candidatas indicados en este documento. No se ha estimado un porcentaje global.

El paquete estable se publica en GitHub Releases. El actualizador consulta ese canal por defecto. El PR de integración de la rama de trabajo y la promoción de ramas siguen su propio flujo de revisión.
