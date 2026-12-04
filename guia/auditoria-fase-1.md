# Informe de cierre · Fase 1

**Fecha:** 1 de diciembre de 2026
**Base:** SAP BDC 1.9.0, commit `dc9ea84`.
**Candidata:** rama `codex/v2-context-csn`. Las pruebas finales usan `6e48d5d`. La RC2 publicada sigue apuntando a `cc8c425`.

## Alcance

Se revisaron las ocho skills de los dos plugins, sus agentes y plantillas, sus puntos de entrada y sus lecturas principales. La comparación funcional usó inventario, una vista SQL, un modelo analítico, task chains, flujos de réplica y documentación de linaje. También se ensayó la selección de contexto de dos tenants sintéticos con el mismo nombre de espacio. Grupo de Vinculación aportó un caso de seguimiento y diagramas gráficos. Sus objetos y reglas de negocio quedan fuera de las reglas generales del plugin.

Los pares se ejecutaron offline con Claude Code y Sonnet 5.5, las mismas entradas y el mismo encargo por par. Se registraron tokens de entrada, incluidos lectura y creación de caché, tokens de salida, llamadas de herramientas y calidad de respuesta. Las corridas midieron el trabajo del modelo con herramientas de lectura. El CLI, MCP, la escritura en SAP, la generación de Word y el rollback completo quedan para sus fases de validación. Las cifras de casos distintos o de revisiones distintas de la candidata no representan un promedio global.

## Inventario de skills

| Skill | Lectura, dependencia o punto de coste identificado | Acciones posteriores |
|---|---|---|
| Datasphere | Importación de todas las reglas desde la plantilla del workspace, búsquedas de antecedentes e inventario paginado. | Fase 2: lectura directa de reglas operativas y búsqueda de antecedentes por objeto. Fase 4: comprobar paginación y alcance por host en el CLI. |
| Revisor CSN | Lecturas reiteradas de ejemplos y diagramas, búsqueda amplia de referencias y comprobaciones manuales de enlaces. | Fase 2: reducir lecturas manteniendo evidencia de reglas aplicadas. Fases 3 y 5: comprobaciones por tipo y revalidación de cambios. |
| Documentador | El agente referencia archivos mediante rutas fijas de Windows. La revisión de consumidores puede recorrer todas las vistas y modelos del espacio. | Fase 2: pasar la raíz del plugin y usar solo el contexto solicitado. Fase 3: resumir el grafo y sus dependencias antes de pasarlo al agente. |
| Init | Configuración puntual. La plantilla anterior importaba las reglas completas en cada sesión. | Fase 2: validar la migración de la importación en una copia de workspace y preservar sus notas. |
| Fuentes AFO | Python ya analiza los libros localmente. El resumen puede crecer con el número de libros y el cruce SAP es opcional. | Fase 3: medir y acotar el resumen en un conjunto grande. Fase 4: validar el cruce opcional con inventarios. |
| Vigilante | Usa historial por objeto y un agente de solo lectura por tenant. Limitar la lectura de un fichero no reduce el historial que devuelve el servidor. | Fases 4 y 5: comprobar aislamiento real y evaluar una selección compacta del historial. |
| Configurar MCP | Configuración explícita. Incluye arranque, parche y comprobación de conexión del tenant configurado. | Fase 4: validar idempotencia, perfiles y permisos de las herramientas. |
| Conectar tenant | Registro y prueba de un MCP por alias. El perfil lean es la opción inicial. | Fase 4: comprobar despacho por tenant, host y workspace con dos conexiones autorizadas. |

## Resultados comparables

| Encargo | Entrada 1.9.0 | Entrada candidata | Variación | Evidencia funcional |
|---|---:|---:|---:|---|
| Inventario exportado | 36.664 | 46.051 | +25,6 % | Ambas localizaron el inventario y los antecedentes pertinentes. La candidata leyó solo 15 líneas de reglas en esta ronda. |
| Revisión de vista SQL | 46.090 | 38.647 | −16,1 % | Coincidieron en que el origen requería verificación. La candidata hizo cinco llamadas frente a seis. |
| Revisión de modelo analítico | 102.440 | 88.378 | −13,7 % | Coincidieron en el origen y en las seis medidas. La candidata contó los 30 atributos comprobados en el CSN. |
| Revisión de task chains | 38.005 | 38.863 | +2,3 % | Ambas detectaron un extremo de enlace inexistente y un destino sin evidencia local en el control negativo. |
| Revisión de flujos de réplica | 34.733 | 35.591 | +2,5 % | Ambas identificaron fuente, carga y destino declarado, y distinguieron el flujo de ejemplo del producto de datos marcado de solo lectura. |
| Resumen del linaje local | 66.762 | 74.614 | +11,8 % | Ambas reconstruyeron Fact → modelo analítico y detectaron la fuente cuyo CSN faltaba. La candidata contó 30 atributos frente a 29 en la base. |

Los primeros tres casos corresponden a la candidata después de acotar las lecturas del revisor, antes del cambio de reglas operativas directas. Los últimos tres corresponden a `6e48d5d`. En réplica, las dos sesiones hicieron cinco llamadas, y en linaje, nueve cada una. La prueba de réplica verificó también un problema del validador: un nombre interno válido con dos puntos no puede conservarse literalmente en un fichero Windows. El caso de linaje usó una redirección explícita de las rutas fijas a cada copia del plugin para poder comparar el método; la ruta fija permanece como hallazgo.

En el caso multitenant, ambas convenciones se mantuvieron separadas. Leer el archivo corto de reglas operativas no redujo los tokens en esa ejecución (51.851 frente a 51.412 con importación completa), y la búsqueda todavía abrió README ajenos al encargo. En un seguimiento del caso Vinculación, acotar la revisión a dos correcciones redujo la entrada un 65 % comparado con repetir una revisión más amplia en la misma candidata. Ese resultado mide el alcance del encargo.

## Cierre y prioridades

**Fase 1 completada.** Queda establecida una línea base de seis encargos, con revisión estática de las ocho skills y límites identificados. Los resultados son mediciones puntuales y tienen variación entre sesiones. No se usa un porcentaje de ahorro global para calificar la candidata.

1. **Fase 2:** acotar los antecedentes antes de abrir README, corregir la resolución de referencias del documentador y verificar que las revisiones acotadas aplican las reglas operativas. Repetir los casos afectados con el mismo protocolo.
2. **Fase 3:** automatizar la comprobación de nodos y enlaces de task chains, tratar nombres SAP que requieren un fichero adaptado en Windows y sintetizar linaje y diferencias de CSN para el agente.
3. **Fases 4 a 8:** validar conexiones, coordinación y regresión, completar actualización y rollback y publicar la versión estable. La ejecución contra SAP se realiza únicamente con la autorización que corresponda.
