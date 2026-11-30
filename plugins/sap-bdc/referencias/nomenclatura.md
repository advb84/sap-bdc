# Nomenclatura SAP Datasphere — v2.0 (equipo SAP BDC Inetum, 06/11/2026)

**De obligado cumplimiento para todo objeto que se cree desde Claude Code.**
Si existe `<alias>\docs\nomenclatura.md` en el tenant, esa versión prevalece (convención propia del cliente).

## 1. Estructura del nombre técnico
```
[Capa][Tipo][Variante]_[Origen/Área]_[Objeto]_[NN]
```
| Pos. | Componente | Valores | Ejemplo |
|---|---|---|---|
| 1 | Capa (1 dígito) | 1 Inbound · 2 Harmonization · 3 Propagation · 4 Reporting · 5 Consumo (Analytic Model) | `3` |
| 2 | Tipo + variante | Código de artefacto (tabla de la sección 3) | `VR` |
| 3 | Origen / Área | Capa 1: sistema origen (`ECC`, `BW`, `S4H`, `S4C`). Capas 2-5: área temática (`FI`, `CO`, `OPS`, `COM`, `HR`…) | `FI` |
| 4 | Objeto | Tabla, CDS o nombre de negocio corto y descriptivo | `SALDOS` |
| 5 | Número (opcional) | 2 dígitos, solo si hay variantes del mismo objeto con propósito distinto | `01` |

Ejemplo: `3VR_FI_SALDOS_01` → Propagation · vista relacional · Finanzas · Saldos · variante 01.

**Excepción — Task Chains:** no llevan dígito de capa, porque orquestan y no pertenecen a ninguna capa: `TC_[Área]_[Objeto]_[NN]` → p. ej. `TC_FI_REAL_VS_PLAN`. El área es la de los objetos que procesa.

## 2. Principios
- **Nombre técnico inmutable:** no se puede renombrar tras guardar. La v2 aplica a objetos nuevos; los existentes solo se sustituyen si se rediseñan.
- **Sin prefijo `SAP`** (reservado al business content de SAP).
- **Caracteres:** solo MAYÚSCULAS, números y guion bajo. Sin espacios, tildes ni caracteres especiales.
- **Business name** (`@EndUserText.label`): descripción legible con espacios; sin guiones bajos ni camel case; evitar abreviaturas.
- **La capa, una sola vez:** el dígito inicial indica la capa; no añadir sufijos `IL` / `HL` / `PL` / `RL`.
- **Columnas:** se unifican en la Harmonization Layer; campos creados a mano en vistas: **máximo 30 caracteres**.
- **Unicidad:** el nombre técnico es único por space; la coherencia entre spaces la garantiza el gobierno del equipo.

## 3. Códigos de artefacto
| Artefacto | Variante | Código |
|---|---|---|
| Tabla local | Relational / Fact / Dimension / Text / Hierarchy | `TR` / `TF` / `TD` / `TT` / `TH` |
| Remote Table | – | `RT` |
| Vista (gráfica o SQL) | Relational / Fact / Dimension / Text / Hierarchy | `VR` / `VF` / `VD` / `VT` / `VH` |
| Analytic Model | – | `AM` |
| Intelligent Lookup | – | `IL` |
| E/R Model | – | `ER` |
| Replication Flow | – | `RF` |
| Data Flow | – | `DF` |
| Transformation Flow | – | `TRF` |
| Task Chain | – | `TC` (sin dígito de capa) |
| Data Access Control | – | `DAC` |

Notas v2: `TA` → `TF` (Analytical Dataset obsoleto, se usa Fact) · `AM` es objeto propio de capa 5 · se elimina `VS` (gráfica/SQL es detalle de implementación) · `TRF` usa 3 letras para no chocar con `TF` · `TC` va sin dígito de capa (decisión del equipo, 06/11/2026).

**Coherencia semántica obligatoria:** la variante del nombre debe coincidir con el *semantic usage* del CSN:
`VR`/`TR` → `DATA_STRUCTURE` (relational dataset) · `VF`/`TF` → `ANALYTICAL_FACT` · `VD`/`TD` → dimensión · `VT`/`TT` → texto · `VH`/`TH` → jerarquía · `AM` → `ANALYTICAL_CUBE`.

## 4. Capas y patrón por capa
| Capa | Contenido | Patrón | Ejemplo |
|---|---|---|---|
| 1 Inbound | Mapeo 1:1 desde la fuente (tabla remota, replicación, Data Flow); filtros/proyección solo si es necesario; sin manipulación | `1TR` / `1RT` / `1TD` / `1TT` + Sistema + tabla/CDS · `1RF` + Sistema + CDS | `1TR_ECC_BSEG`, `1RT_S4H_ACDOCA`, `1RF_S4H_ZCDS_SALDOS`, `1TD_ECC_T001`, `1TT_ECC_T006T` |
| 2 Harmonization | Proyecciones: selección y renombrado de columnas, filtros técnicos estáticos; DAC | `2VR` + Área + tabla/CDS · maestros `2VD`/`2VT`/`2VH` + Área + desc. | `2VR_FI_BSEG`, `2VD_FI_SOCIEDAD`, `2VD_FI_CUENTA` |
| 3 Propagation | Joins, uniones, agregaciones, filtros dinámicos; hechos y su asociación a dimensiones | `3VR` + Área + desc. (o `3VF` si es hecho) | `3VR_FI_SALDOS` |
| 4 Reporting | Hechos para consumo: asociaciones a maestros, jerarquías, cálculos; DAC | `4VF` + Área + desc. | `4VF_FI_SALDOS` |
| 5 Consumo | Analytic Model: medidas restringidas/calculadas, variables | `5AM` + Área + desc. | `5AM_FI_BALANCE`, `5AM_FI_QUERY_001` |

Flujo típico: `1TR_ECC_<tabla>` → `2VR_<ÁREA>_<tabla>` → `3VR_<ÁREA>_<desc>` → `4VF_<ÁREA>_<desc>` → `5AM_<ÁREA>_<desc>` (+ maestros `2VD_<ÁREA>_<desc>` asociados).

## 5. Spaces
- Formato `[ÁREA]_[PROPÓSITO]`; máx. 20 caracteres; mayúsculas, números y guion bajo.
- Ejemplos: `FIN_INB` (capa 1), `FIN_CORE` (capas 2-3), `FIN_RPT` (capas 4-5), `CMN_MD` (maestros compartidos).
- Prohibido: `SYS`, `CREATE`, `SYSTEM`, `PUBLIC`, `DBADMIN`, `MONITORING`, prefijo `DWC_` y prefijo `SAP_`.

## 6. Conexiones
- Formato `[TIPO]_[SISTEMA]`, con el mismo código de sistema que en Inbound: `ABAP_ECC`, `ABAP_BW`, `S4OP_S4H`, `S4CL_S4C`, `SQL_<SISTEMA>`, `ORA_<SISTEMA>`.
- Sin sufijo de entorno (DEV/QAS/PRD), sin módulos (FI, CO) y sin sufijo `_CON`.

## 7. Cómo debe aplicarla Claude Code
1. **Antes de proponer nombres**, determina capa, tipo/variante, origen o área y objeto. Si la capa o el área no están claras, **pregunta**; no las inventes.
2. **Valida cada nombre técnico** con esta expresión antes de generar el CSN:
   `^([1-5](TR|TF|TD|TT|TH|RT|VR|VF|VD|VT|VH|AM|IL|ER|RF|DF|TRF|DAC)|TC)_[A-Z0-9]+_[A-Z0-9_]+$`
   (las Task Chains empiezan por `TC_` sin dígito; un `4TC_…` es no conforme) y comprueba además: capa coherente con el patrón de la sección 4, variante coherente con el semantic usage, sin prefijo `SAP`, `_NN` solo si hay variantes reales.
3. **Business name** en `@EndUserText.label` del objeto: legible, con espacios, sin abreviaturas.
4. **Columnas nuevas** (CASE, cálculos, renombrados): máximo 30 caracteres, coherentes con los nombres ya armonizados en la capa 2.
5. **En la propuesta** muestra una tabla `Nombre técnico | Business name | Capa | Tipo | Justificación`.
6. **Si el usuario pide un nombre que incumple la norma**, avisa, propone el nombre correcto y solo continúa con el no conforme si lo confirma explícitamente (anótalo en el README del desarrollo).
7. **Objetos existentes** con nombres anteriores a la v2 no se renombran (nombre inmutable): se respetan como origen y solo se sustituyen si se rediseñan.
