# Buenas prácticas de modelado en SAP Datasphere (checklist del documentador)

Resumen de las recomendaciones de SAP para modelar en SAP Datasphere, adaptado a la norma del equipo (`nomenclatura.md`). Lo usan el agente **documentador-dsp** para evaluar un modelo y el **revisor-csn** como contexto. Cada punto tiene un código `BP-xx`, qué mirar en el CSN y la gravedad si no se cumple (⛔ crítico · ⚠️ mejora · ℹ️ nota).

Si algo no se puede comprobar con el CSN (persistencia real, volúmenes, tiempos), se marca **No comprobado**: nunca se supone.

## A. Arquitectura por capas
| Código | Buena práctica | Qué mirar en el CSN | Gravedad |
|---|---|---|---|
| BP-01 | **Arquitectura por capas**: Inbound (datos tal cual llegan) → Harmonization (limpieza, tipos, nombres comunes) → Propagation (lógica de negocio, Facts y dimensiones reutilizables) → Reporting → Consumo (modelo analítico). Cada objeto, en una sola capa. | Dígito de capa del nombre frente a lo que hace el objeto; saltos de capa (p. ej. un AM directamente sobre una tabla de inbound). | ⚠️ |
| BP-02 | **Inbound sin lógica**: replication flows o tablas remotas a tablas locales sin transformaciones; como mucho, filtros de carga. | Vistas de capa 1 con CASE, joins o agregaciones. | ⚠️ |
| BP-03 | **Espacios por capa o área** y compartición entre espacios en lugar de copiar datos. | Objetos duplicados en varios espacios; referencias entre espacios. | ℹ️ |
| BP-04 | **Reutilización**: una Fact o dimensión armonizada la consumen varios modelos; no se repite la misma lógica en vistas paralelas. | Vistas con la misma fuente y lógica casi igual; copias `_1`, `_BCKP`, `_borrar`. | ⚠️ |

## B. Semántica
| Código | Buena práctica | Qué mirar en el CSN | Gravedad |
|---|---|---|---|
| BP-10 | **Semantic usage correcto**: Fact para movimientos con medidas; Dimension para maestros; Text para textos; Hierarchy para jerarquías. *Analytical Dataset* está obsoleto: usar Fact + modelo analítico. | `@ObjectModel.modelingPattern` / `@Analytics.dataCategory`; variante del nombre (`VF`, `VD`, `VT`, `VH`). | ⚠️ (Analytical Dataset: ⛔ en desarrollos nuevos) |
| BP-11 | **Claves definidas y únicas** en dimensiones y textos (son la base de asociaciones y jerarquías). | `key: true` en elementos; claves que no identifican la fila. | ⚠️ |
| BP-12 | **Asociaciones en vez de joins** para atributos y textos de dimensiones: se resuelven solo cuando se usan. | Joins a dimensiones o textos solo para traer descripciones; `associations` presentes. | ⚠️ |
| BP-13 | **Textos dependientes de idioma** con vista Text y asociación de texto (`@ObjectModel.text.association`), no columnas de descripción fijas. | Columnas `*_TXT` copiadas en la Fact. | ℹ️ |
| BP-14 | **Medidas con semántica**: importes con moneda (`@Semantics.amount.currencyCode`), cantidades con unidad; tipo de agregación definido. | `@Aggregation.default`, `@AnalyticsDetails.measureType`, anotaciones de moneda/unidad. | ⚠️ |
| BP-15 | **Nombres de negocio y descripciones** claros en todos los objetos y columnas visibles, en un solo idioma por proyecto. | `@EndUserText.label` vacío, mezcla de idiomas, etiquetas técnicas. | ℹ️ |

## C. Rendimiento
| Código | Buena práctica | Qué mirar en el CSN | Gravedad |
|---|---|---|---|
| BP-20 | **Persistir donde se paga**: vistas costosas (muchos joins, fuentes remotas, cálculos pesados) en capas intermedias, no la vista de consumo. Medir con *View Analyzer*. | Vistas con muchos joins sobre tablas remotas sin persistencia intermedia (si la persistencia no se ve en el CSN: No comprobado). | ⚠️ |
| BP-21 | **Filtrar pronto**: los filtros, en la vista más baja posible, para que se empujen al origen. | Filtros sobre columnas calculadas en capas altas; WHERE después de agregaciones. | ⚠️ |
| BP-22 | **Solo las columnas necesarias**; evitar `SELECT *` hacia arriba con columnas que nadie usa. | Proyecciones con todas las columnas del origen. | ℹ️ |
| BP-23 | **Agregar con pocas columnas de agrupación**: un GROUP BY con decenas de campos (documento, textos…) apenas reduce filas y encarece. | `groupBy` largos; agregaciones que incluyen textos. | ⚠️ |
| BP-24 | **Joins con cardinalidad indicada** y del tipo correcto (INNER cuando no hay huérfanos); sin joins por columnas calculadas. | Joins sin cardinalidad; `on` con CASE o funciones. | ⚠️ |
| BP-25 | **Tipos coherentes y conversiones explícitas** (`CAST`), sobre todo en UNION y en comparaciones de texto con número. | Conversiones implícitas; UNION de tipos distintos. | ⚠️ |
| BP-26 | **Pocas capas de vistas encadenadas** sin necesidad (cada capa debe aportar algo). | Cadenas largas de vistas que solo renombran o proyectan. | ℹ️ |
| BP-27 | **Federación con cuidado**: consultar en remoto solo volúmenes pequeños; replicar (real-time o snapshot) lo grande. | Tablas remotas grandes consumidas sin replicar. | ⚠️ |

## D. Consumo y seguridad
| Código | Buena práctica | Qué mirar en el CSN | Gravedad |
|---|---|---|---|
| BP-30 | **Modelo analítico como capa de consumo** de SAC: medidas restringidas y calculadas, variables y jerarquías en el AM, no en vistas de consumo. | Stories sobre vistas; medidas calculadas repetidas en vistas. | ⚠️ |
| BP-31 | **Exponer solo la capa de consumo** (`@DataWarehouse.consumption.external`). | Vistas intermedias expuestas. | ℹ️ |
| BP-32 | **Variables de valor único** si el modelo se consume por OData/API (las de selección múltiple o rango no se admiten: KBA 3501298). | `@Consumption.filter` con `multipleSelections` / `RANGE` en modelos para API. | ⚠️ |
| BP-33 | **Data Access Controls** en las Facts y dimensiones que lo necesitan, y en la capa que consumen los usuarios. | `@DataWarehouse.dataAccessControl` / DAC asignados. | ⚠️ (⛔ si hay datos sensibles sin DAC) |
| BP-34 | **Sin credenciales ni datos personales** innecesarios en definiciones. | Literales con usuarios, contraseñas, correos. | ⛔ |

## E. Operación
| Código | Buena práctica | Qué mirar | Gravedad |
|---|---|---|---|
| BP-40 | **Task chains** para orquestar cargas, persistencias y flujos en orden de dependencias, con monitorización. | Persistencias o flujos sin task chain; orden de pasos. | ⚠️ |
| BP-41 | **Delta** en replication flows de volúmenes grandes; cargas iniciales separadas e identificadas. | `RUN_PERMANENT` / delta; flujos `_HIST`. | ℹ️ |
| BP-42 | **Objetos obsoletos fuera**: copias, backups y pruebas (`_borrar`, `BCKP_`, `_1`) se eliminan o se documentan. | Nombres con esos sufijos/prefijos. | ℹ️ |
| BP-43 | **Nomenclatura del proyecto** (`nomenclatura.md` o la del cliente) en todos los objetos nuevos. | Expresión regular de la norma. | ⚠️ |

## Fuentes
- SAP Help Portal, *SAP Datasphere: Acquiring, Preparing and Modeling Data* (capítulos de semantic usage, asociaciones, persistencia de vistas, View Analyzer, modelos analíticos y Data Access Controls).
- SAP Community, artículos de SAP sobre arquitectura por capas en SAP Datasphere (Inbound, Harmonization, Propagation, Reporting).
- SAP Note / KBA 3501298 (variables de selección múltiple y OData).
- Norma de nomenclatura v2 del equipo (`nomenclatura.md`).
