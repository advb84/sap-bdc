# Referencias CSN — índice

Ejemplos generales para crear objetos de SAP Datasphere por CLI en **cualquier tenant**. Todos los nombres siguen `..\nomenclatura.md`.

Para una familia o subtipo sin ejemplo, sigue la [guía de objetos CLI](../objetos-cli.md).

## Cómo usarlos
1. Elige el ejemplo del tipo de objeto que se va a crear (tabla de abajo) y cópialo a la carpeta del desarrollo.
2. Cambia nombres técnicos, etiquetas, columnas y referencias (`from`, `target`, `sourceEntity`, conexiones…) por los del desarrollo. Valida los nombres con la expresión regular de la norma.
3. Crea en orden de dependencias: tablas → vistas de texto → dimensiones → DAC → hechos → modelos analíticos → flujos → task chains.
   `datasphere objects <tipo CLI> create --space <ESPACIO> --file-path <fichero.json> --host <HOST>`
4. Relee con `read` y valida datos. Si el ejemplo estaba **sin probar** y ha funcionado, cambia su estado en esta tabla.

**Estado:**
- **Validado:** creado con `create` en un tenant real (y ejecutado o cuadrado con datos, si aplica).
- **Sin probar:** (ninguno ahora mismo) estructura copiada de objetos reales desplegados (contenido SAP o del tenant), pero todavía no se ha creado un objeto propio con ella. Primer uso: en un espacio de pruebas. Si `create` falla, haz la pieza en el editor, expórtala con `read` y corrige el ejemplo.

## Ejemplos
| Fichero | Tipo CLI | Nombre del ejemplo | Qué muestra | Estado |
|---|---|---|---|---|
| `ejemplo_tabla_local.json` | `local-tables` | `1TR_S4C_EJEMPLO` | Tabla local con clave, String, Date, Decimal | Validado |
| `ejemplo_vista_fact.json` (+ `.sql`) | `views` | `4VF_FI_REAL_VS_PLAN` | Vista SQL Fact: CASE, filtro, medidas SUM, columnas renombradas | Validado (cuadre al céntimo) |
| `ejemplo_modelo_analitico.json` | `analytic-models` | `5AM_FI_REAL_VS_PLAN` | AM sobre una vista Fact: atributos y medidas base | Validado (cuadre al céntimo) |
| `ejemplo_task_chain.json` | `task-chains` | `TC_FI_REAL_VS_PLAN` | Task chain con un paso `VIEWS/PERSIST` | Validado (ejecutada) |
| `ejemplo_modelo_analitico_avanzado.json` | `analytic-models` | `5AM_FI_REAL_VS_PLAN_AVANZADO` | El AM validado + medida **restringida**, **calculada** (con división protegida) y **count distinct** | Validado (datos: restringida = BUDGET01 al céntimo; división por cero → null; count distinct cuenta el vacío como valor) |
| `ejemplo_vista_texto.json` | `views` | `2VT_FI_CENTRO_COSTE` | Vista de texto `LANGUAGE_DEPENDENT_TEXT` (`@Semantics.language`, `@Semantics.text`) | Validado (create + read) |
| `ejemplo_vista_dimension.json` | `views` | `2VD_FI_CENTRO_COSTE` | Dimensión `ANALYTICAL_DIMENSION` con asociación de **texto** y **jerarquía padre-hijo** | Validado (create + read) |
| `ejemplo_dac.json` | `data-access-controls` | `2DAC_FI_SOCIEDAD` | DAC de tipo operador y valores sobre una tabla de permisos | Validado (create + read) |
| `ejemplo_vista_fact_asociaciones.json` | `views` | `4VF_FI_COSTES` | Vista Fact con **asociación a dimensión** (elements + mixin) y **DAC aplicado** | Validado (create + read) |
| `ejemplo_replication_flow.json` | `replication-flows` | `1RF_S4C_YY1_EJEMPLO` | Replicación de una CDS de S/4HANA Cloud (`CDS_EXTRACTION`) a tabla local. La tabla destino debe existir (`isNew: false`) | Validado (create; no ejecutado) |
| `ejemplo_replication_flow_data_product.json` | — (solo lectura) | `analytics.AbsenceManagement:v1.RepFlow` | Replication flow que **genera SAP** al instalar un data product (delta con `Change_Type`/`Change_Date`). No se crea: sirve para entender los que ya existen | Referencia |
| `ejemplo_data_flow.json` | `data-flows` | `2DF_FI_EJEMPLO` | Data flow origen → tabla local, mapeo de columnas, upsert | Validado (create; no ejecutado) |
| `ejemplo_transformation_flow.json` | `transformation-flows` | `2TRF_FI_EJEMPLO` | Transformation flow: vista de transformación → tabla local | Validado (create; no ejecutado) |
| `ejemplo_context.json` | `contexts` | `fi.ejemplo` | Context de tipo namespace (prefijo con puntos de los nombres técnicos, como `sap.sf.ben`). La norma v2 no los usa | **No se puede crear**: `NAMESPACE_NOT_ALLOWED` (namespaces reservados a contenido SAP/partners). Solo referencia |
| `ejemplo_package.json` | `packages` | `FI_REAL_VS_PLAN` | Paquete de transporte (`repositoryPackages`, `requires`, propiedades). La norma v2 no fija su nombre | Validado (create: `Saved`, sin deploy) |
| `ejemplo_gen.py` | — | — | Generador de vista Fact + AM desde el CSN origen (produce los dos ejemplos validados) | Validado |
| `ejemplo_vista_grafica.json` | `views` | `2VR_FI_SOCIEDAD_GRAFICA` | **Vista gráfica** (Graphical View Builder): origen remoto → Filter → Projection (quita y renombra columnas) → Calculated Columns → Output, expuesta | Validado (11/11/2026: create + read idéntico + datos por MCP + diagrama correcto en el editor) |
| `ejemplo_vista_grafica_gen.py` | — | — | Generador de la vista gráfica: construye `query` en CXN y el `uiModel` a la vez y comprueba las referencias internas. Lee el CSN del origen de `ref\<ORIGEN>.json` | Validado (lo sustituye `vista_grafica.py`) |
| `ejemplo_vista_grafica_texto.json` | `views` | `2VT_FI_SOCIEDAD` | **Vista gráfica de texto**: clave + idioma (calculado) + texto, con el texto asignado a la clave (*Text / Association*) | Validado (11/11/2026: create/update + read idéntico + datos por MCP + editor) |
| `ejemplo_vista_grafica_dimension.json` | `views` | `2VD_FI_SOCIEDAD` | **Vista gráfica de dimensión**: asociación de **texto** a la vista de texto + **jerarquía padre-hijo** (padre calculado) + renombrado | Validado (11/11/2026: create + read idéntico + datos por MCP + editor) |
| `ejemplo_vista_grafica_fact.json` | `views` | `2VF_FI_PARTIDAS_MAYOR` | **Vista gráfica Fact**: filtro, medidas renombradas y **medida calculada**, **asociación a la dimensión** | Validado (11/11/2026: create + read idéntico + editor). Origen remoto federado: no consultes datos si la vista no está persistida |
| `ejemplo_vista_grafica_join.json` | `views` | `2VD_FI_SOCIEDAD_ATRIB_TEXTO` | **Vista gráfica con JOIN**: atributos LEFT JOIN textos por clave; la proyección quita la clave repetida; el texto se asigna a la clave dentro de la dimensión | Validado (11/11/2026: create + read idéntico + datos: 57 filas, sin duplicar + editor) |
| `ejemplo_vista_grafica_agregacion.json` | `views` | `2VR_FI_SOCIEDADES_POR_PAIS` | **Vista gráfica con AGREGACIÓN**: proyección → calculada constante → `SUM` agrupando por el resto | Validado (11/11/2026: create + read idéntico + datos: la suma es igual al número de filas del origen + editor) |
| `ejemplo_vista_grafica_union.json` | `views` | `2VR_FI_CATALOGO_TEXTOS` | **Vista gráfica con UNION ALL**: dos orígenes con renombrados a columnas comunes, filtro en una rama y columna que falta en otra (→ NULL) | Validado (11/11/2026: create + read idéntico + datos: 57 + 1 filas + editor) |
| `vista_grafica.py` | — | — | **Librería de vistas gráficas**: semánticas `relacional`/`texto`/`dimension`/`fact` y flujo en **cadena** (un origen) o en **grafo** (`cfg["nodos"]`: origen, filtro, proyección, calculadas, join, agregación, unión). La configuración se documenta en su docstring | Validado (reproduce los 7 ejemplos) |
| `ejemplo_vistas_graficas_gen.py` | — | — | Configuraciones de los 7 ejemplos gráficos. **Plantilla a copiar** como `gen.py` del desarrollo | Validado |
| `ejemplo_replication_flow_odp_delta.json` | `replication-flows` | `1RF_ECC_DOCUMENTOS_DEMO_DELTA` | ODP/ABAP con inicial + delta y captura de cambios | Referencia sintética basada en exportaciones verificadas. Requiere adaptar y validar |
| `ejemplo_tabla_local_particiones.json` | `local-tables` | `1TR_ECC_DOCUMENTOS_DEMO_Delta` | Forma de la anotación RANGE en una tabla local de cambios | Referencia sintética. Usar sobre la exportación real de la tabla |

### Replicación ODP, captura y particiones

- Confirma capacidades de la conexión y del extractor. En el patrón observado, `loadType=REPLICATE` corresponde a inicial + delta. Mantén `truncate=false` si la carga no requiere reemplazar el destino.
- La captura es una decisión del diseño. En las exportaciones estudiadas, el destino físico `<objeto>_Delta` declara metadatos CDC y columnas `Change_Type` y `Change_Date`; `<objeto>` queda como vista de activos. Relee ambos y conserva la clave y su orden según el contrato de origen y destino. Verifica los tipos de RF frente a un export del mismo conector. La longitud de una cadena no prueba que sea fecha.
- En el patrón comprobado, el CLI rechazó la actualización de la vista de activos como tabla local. Para particionar, exporta la tabla física de cambios, añade `@DataWarehouse.partition` a una copia y revisa elementos, límites y rangos frente a los datos del tenant. No reutilices los cortes del ejemplo como valores de negocio.
- Que el CSN pase comprobaciones locales no acredita que el flujo se ejecute ni que el extractor admita delta. Mantén la confirmación explícita de creación, actualización y primera ejecución por separado.


## Dónde va cada pieza (resumen)
**Vista gráfica:** `definitions.<VISTA>` es un CSN normal, sin `@DataWarehouse.sqlEditor.query`. Lleva `elements` y una `query.SELECT` en CXN **plana** si solo hay filtro, proyección y calculadas: `from.ref` + `columns` + `where`. Las columnas calculadas van con `xpr`/`func` y los renombrados con `as`. Lo que la hace gráfica está en `editorSettings.<VISTA>`:
- `editor.default = lastModifier = "GRAPHICALVIEWBUILDER"`.
- `uiModel`: es **un JSON serializado como texto**, con `{contents: {<uuid>: objeto}}`.
  - `Model` (con `output`, `nodes` y `diagrams`) → nodos `Entity` (`remote.connection/table`) → `Filter` (`condition` en SQL) → `RenameElements` (proyección) → `CalculatedElements` → `Output` (`type: graphicView`, `isAllowConsumption`). Cada nodo apunta al siguiente con `successorNode`.
  - Cada columna se repite como `Element` en cada nodo y se enlaza con `successorElement`. En un renombrado, `name` conserva el nombre original y `newName` lleva el nuevo; la `expression` del nodo calculado usa los nombres del nodo anterior. Si una columna no aparece en un nodo, la proyección la elimina.
  - El diagrama se compone de un `ui.Diagram` con `symbols`: un `EntitySymbol`/`FilterSymbol`/`RenameSymbol`/`CalculatedSymbol`/`OutputSymbol` por nodo (`object` → nodo, `x`/`y`) y un `AssociationSymbol` por flecha (`sourceSymbol`/`targetSymbol`, `points`).
  - Los uuid se inventan; basta con que todas las referencias apunten a objetos existentes, y eso lo comprueba el generador.
- **Lo que cambia según la semántica** (lo resuelve `vista_grafica.py`):
  | Semántica | CSN | `Output` del uiModel | Elementos de salida |
  |---|---|---|---|
  | Relacional | `DATA_STRUCTURE` | sin `dataCategory` | `isKey`/`isNotNull` en las claves |
  | Texto | `LANGUAGE_DEPENDENT_TEXT`; `@Semantics.language` y `@Semantics.text`; en la clave `@ObjectModel.text.element: [{=: <texto>}]` | `dataCategory: TEXT` | `semanticType` `@Semantics.language` / `@Semantics.text`; en la clave, `labelElement` → id del elemento de texto |
  | Dimensión | `ANALYTICAL_DIMENSION`; `@Analytics.dimension` en todas; `@ObjectModel.text.association` / `foreignKey.association`; `@Hierarchy.parentChild` | `dataCategory: DIMENSION`; `associations` (solo las de clave externa); `hierarchies` | `isDimension`; `foreignText` / `foreignKey` = nombre de la asociación |
  | Fact | `ANALYTICAL_FACT` con capacidades `ANALYTICAL_PROVIDER` + `ANALYTICAL_FACT`; medidas `@AnalyticsDetails.measureType BASE` + `@Aggregation.default SUM` | `dataCategory: FACT`; `associations` | medidas: `isMeasure`, `defaultAggregation: SUM`, `dataType` |
- **Asociaciones:** en el CSN van como un elemento `cds.Association`, un `mixin` con `$projection` y una columna `{ref:[_Asoc]}`; con mixin, los `ref` de las columnas van sin el prefijo de tabla. En el uiModel:
  - un `Association` con `source` = Output, `target` = un `DimensionNode` y `mappings`;
  - el `DimensionNode` describe la vista destino (`type` "View (Text)"/"View (Dimension)", `dataCategory` y sus columnas como `Element`) y no tiene símbolo en el diagrama;
  - un `ElementMapping` por cada par de columnas (`source` = elemento de salida, `target` = elemento del DimensionNode);
  - `Model.associations` las lista todas.
- **Jerarquía padre-hijo:** un `sap.cdw.commonmodel.ParentChildHierarchy` con `parentElement` y `childElement` apuntando a ids de elementos de **salida**, referenciado desde `Output.hierarchies`.
- **Join, agregación y unión** (los resuelve `vista_grafica.py`, forma grafo):
  | Nodo | CXN | uiModel |
  |---|---|---|
  | Join | `from: {join: left\|inner\|…, args: [A, B], on: [...]}`; columnas con `ref [alias, col]`. Una entrada que es una tabla sin tocar va como `{ref:[tabla]}`; si no, se envuelve como `{SELECT…, as: "<nombre del nodo>"}` (`"Join 1"`, `"Calculated Columns 2"`…) | `Join` con `type`, `leftInput`/`rightInput` (ids de los nodos de entrada), `mappings` → un `ElementMapping` por condición (`source`/`target` = elementos de los nodos de entrada); `elements` = columnas de las dos entradas (la repetida aparece dos veces); `JoinSymbol` |
  | Agregación | Subconsulta `{SELECT {from, columns (con func SUM/MAX… en las agregadas), groupBy (expresiones del resto)}, as: "Aggregation 1"}`; fuera, `ref ["Aggregation 1", col]` | `AggregatedElements` (`condition: ""`); elementos con `expression` = nombre, `isCalculated`, y en las agregadas `defaultAggregation` + `isAggregated`; `AggregationSymbol` |
  | Unión | `from: {SET: {op: union, all: true, args: [SELECT, SELECT]}, as: "Union 1"}`; cada rama lista todas las columnas en el mismo orden, con `{val: null, as: col}` si le falta; fuera, `ref ["Union 1", col]` | `Union` (`isUnionAll`); elementos con `expression` `"\"col\""`; los elementos de cada rama enlazan por nombre (`successorElement`); `UnionSymbol` |
  | Proyección | (solo cambia `columns`) | Las columnas quitadas **se quedan** en el nodo con `isRemoved: true` y sin `successorElement` |
- **Todavía sin ejemplo:** parámetros de entrada (`Parameter`), vistas que consumen otras con parámetros (`ViewParameter`, `ReferenceEntity`), `distinct` en la proyección, orígenes que son vistas (la `Entity` lleva `type: 3` y `dataCategory`), objetos compartidos de otro espacio (`ref ["ESPACIO.OBJETO"]`) y la semántica Hierarchy independiente. Exporta una vista real que los tenga y replícala.

**Vista Fact (SQL):** `@ObjectModel.modelingPattern/supportedCapabilities = ANALYTICAL_FACT`, `@DataWarehouse.consumption.external`, `@DataWarehouse.sqlEditor.query` (SQL legible), `elements` tipados y `query.SELECT` en CXN (`from.ref`, `columns` con `ref`/`as`/`xpr`, `where`). Medidas: `@Analytics.measure: true` y `@Aggregation.default {#: SUM}`.

**Modelo analítico:** tres partes que tienen que cuadrar entre sí.
| Parte | Medida base | Restringida | Calculada | Count distinct |
|---|---|---|---|---|
| `definitions.<AM>.elements.<M>` | `measureType BASE` | `measureType RESTRICTION` | `measureType CALCULATION` + `@Aggregation.default FORMULA` | `BASE` + `@Aggregation.default COUNT_DISTINCT` + `referenceElement` + `type cds.Integer` |
| `query.SELECT.columns` | `{"ref": [VISTA, campo], "as"}` | `xpr: case when $projection.attr in (val) then $projection.base end` | `xpr` de la fórmula con `$projection` | `{"val": null, "as"}` |
| `businessLayerDefinitions.<AM>.measures.<M>` | `FactSourceMeasure` + `measureMapping` | `RestrictedMeasure` + `key` (base) + `formula`/`formulaRaw`/`elements` | `CalculatedMeasure` + `formula`/`formulaRaw`/`elements` | `CountDistinct` + `countDistinctAttributes` |

En `formula`, los operandos son índices `[0]`, `[1]`… a `elements` (`Attribute`/`Element` con `key`, o `ConstantValue` con `value`).

**Dimensión asociada en el AM** (aún sin ejemplo completo; patrón del contenido SAP): la vista Fact necesita la asociación (ver `ejemplo_vista_fact_asociaciones.json`); en el AM se añaden
- `query.SELECT.mixin.<_asoc>` (`type cds.Association`, `on` con `$projection`, `target "<ESPACIO>.<vista>"` si es de otro espacio),
- columnas `{"ref": ["_asoc", "campo"], "as": "campo_Sufijo"}` y su element con `@Analytics.navigationAttributeRef ["_asoc", "campo"]`,
- en la business layer: `sourceModel.dimensionSources.<_asoc>` (`dataEntity.key`, `associationContexts[{sourceKey <fact>, sourceType Fact, associationSteps [<asociación>]}]`, `technicalAffix`), atributos `DimensionSourceAttribute` con `sourceKey "<_asoc>"`, y en el atributo de la fact `usedForDimensionSourceKey "<_asoc>"`.

**Asociación en una vista:** se declara dos veces, en `elements._X` (con `on` sin `$projection`) y en `query.SELECT.mixin._X` (con `$projection`), y se publica con la columna `{"ref": ["_X"]}`.

**Texto y jerarquía:** en la dimensión, la clave lleva `@ObjectModel.text.association {"=": "_Texto"}` (o `@ObjectModel.text.element` si el texto es una columna propia); jerarquía padre-hijo con `@Hierarchy.parentChild` en la entidad.

**DAC:** definición en `@DataWarehouse.dataAccessControl.definition`; uso en la vista protegida con `@DataWarehouse.dataAccessControl.usage [{target, on}]`.

## Sin ejemplo todavía
- **Variables del AM:** no hay ninguna en los tenants revisados. Crear una en el editor, exportar con `read` y añadir aquí.
- **Remote tables, E/R models, intelligent lookups, business entities, fact models, consumption models, types, services:** el CLI los soporta, pero todavía no hay ejemplo validado. Cuando haga falta uno: crearlo en el editor, exportarlo con `read` y añadirlo aquí.
- **Ontologies:** `objects ontologies list` falla en todos los espacios (`Failed to output a list of the objects in JSON format`).
- **Nombres de packages y contexts:** la norma v2 no los define; conviene que el equipo fije una regla.

## Prueba de los ejemplos
Los ejemplos marcados como **Validado** se han creado y desplegado con `create` en un tenant real, en un espacio de pruebas; las vistas y modelos analíticos se han cuadrado con datos. Los flujos (RF, DF, TRF) se crearon pero no se ejecutaron: falta probar una ejecución con datos. El context no se puede crear (`NAMESPACE_NOT_ALLOWED`).

## Origen
Construidos a partir de la estructura de objetos desplegados (contenido estándar de SAP y objetos propios de prueba), con nombres, etiquetas y conexiones sustituidos por valores genéricos de ejemplo.

Para preparar una cadena de persistencia con tareas previas y programarla, sigue [Task chains](task_chains.md).

## Distribución de diagramas gráficos

Las vistas generadas con `build_view` colocan el flujo principal en horizontal, mantienen la entrada izquierda de un join como principal y acercan las demás ramas a su nodo de destino. La separación tiene en cuenta el tamaño de los símbolos. Los enlaces son rectos o se trazan con giros en ángulo recto.

Para reordenar una vista gráfica exportada con un diagrama, una salida y un sucesor por símbolo, genera una copia en otra carpeta. Mantén el nombre del archivo para validar después con `validar_csn.py`:

```powershell
python "<referencias>/csn/vista_grafica.py" "ref/3VR_FI_SALDOS.json" "3VR_FI_SALDOS.json"
```

El comando preserva UUID, conexiones, alias, expresiones, consultas y parámetros. Cambia las posiciones y los puntos de los enlaces dentro de `uiModel`. El destino debe ser un fichero nuevo. Comprueba el resultado en una vista previa y, tras una actualización autorizada, abre el diagrama en el editor. El aspecto final depende de cómo Datasphere renderice los símbolos.
