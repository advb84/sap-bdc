# Reglas de trabajo con SAP Datasphere — equipo SAP BDC de Inetum

Estas reglas se aplican a toda tarea con SAP Datasphere. En este documento:
- **Workspace** es la carpeta del proyecto donde se trabaja (la que contiene el `CLAUDE.md` creado por `/sap-bdc:init`).
- **Referencias** es la carpeta `referencias/` del plugin; la skill `sap-bdc:datasphere` da su ruta absoluta.

## Estructura del workspace
```
<workspace>\
├── CLAUDE.md                          ← reglas mínimas (creado por /sap-bdc:init)
├── README.md
├── comprobar_entorno.cmd              ← verifica Node, CLI y sesión
├── _plantilla\                        ← se copia para dar de alta un tenant
└── <alias>\                           ← un tenant (p. ej. inetum-bdc)
    ├── tenant.cmd                     ← DSP_TENANT, DSP_HOST, DSP_AUTH_URL, DSP_TOKEN_URL (SIN credenciales)
    ├── scripts\login.cmd | listar_objetos.cmd
    ├── docs\                          ← aprendizajes.md y, si el cliente la tiene, nomenclatura.md
    └── espacios\<ESPACIO>\
        ├── inventario\                ← salida de listar_objetos.cmd
        └── <desarrollo>\              ← README.md, ref\, *.json (CSN), *.sql, gen.py, log_*.txt
```

## Referencias del plugin
```
referencias/
├── reglas.md                  ← este fichero
├── nomenclatura.md            ← NORMA DE NOMENCLATURA v2 del equipo (obligatoria)
├── nomenclatura_plantilla.md  ← plantilla para la convención propia de un cliente
├── csn/                       ← un ejemplo CSN por tipo de objeto + generadores (índice: csn/README.md)
└── documentos/                ← documentos Word con formato Inetum (librería + exportar a PDF; ver su README.md)
```
Además, `tenants/<alias>/conocimiento.md` del plugin recoge lo que el equipo sabe de cada tenant compartido (hoy, `inetum-bdc`). Léelo al trabajar con ese tenant.

Las referencias son de solo lectura y no nombran tenants ni espacios concretos. Para un desarrollo, **copia** el ejemplo o generador al directorio del desarrollo y adáptalo allí.

## Al empezar cualquier tarea
1. **Tenant:** identifica la carpeta `<alias>` con la que se trabaja. Si el usuario no lo dice y hay más de uno, pregunta. Lee su `tenant.cmd`. Si el workspace no existe todavía, propone ejecutar `/sap-bdc:init`.
2. **Espacio:** identifica el espacio técnico (mayúsculas). Si no existe `<alias>\espacios\<ESPACIO>\`, créalo al primer uso.
3. **Contexto:** localiza en `<alias>\docs\` y en el conocimiento compartido del tenant los apartados aplicables al objeto, espacio u operación. Para antecedentes, busca primero por nombre técnico, dependencia o proceso en el espacio activo y abre únicamente las coincidencias pertinentes. Incluye el README del desarrollo actual cuando exista y afecte al alcance.
4. **Entorno:** si es la primera operación de la sesión, comprueba `datasphere --version` y `datasphere spaces list --host <DSP_HOST>`. Si falla la autenticación, pide al usuario que ejecute `<alias>\scripts\login.cmd` (requiere navegador y SSO; no lo hagas tú).

## Reglas obligatorias
1. **Todo comando del CLI lleva `--host <DSP_HOST>`** del tenant activo. Nunca dependas del host por defecto ni del último login.
2. **Lectura libre, escritura con confirmación.** `list` y `read` se ejecutan sin preguntar. Antes de una operación que cambie el estado en SAP (incluidas `create`, `update`, `delete` y las ejecuciones de task chains), muestra qué va a ocurrir, tenant, espacio y fichero si aplica. Espera un OK explícito que cubra esa operación.
3. **Producción:** no modificar objetos originales directamente. Práctica del equipo: ajustar una copia, validar con un informe SAC sobre la copia, aplicar al original y borrar la copia. Desarrollos nuevos solo en capa de modelado.
4. **Credenciales:** nunca en ficheros del workspace, logs ni salidas. El CLI las pide en el login. Las del MCP van siempre cifradas con el plugin `sap-bdc-datos`: las de inetum-bdc las guarda Claude Code y las de los clientes, el Administrador de credenciales de Windows (`/sap-bdc-datos:conectar`). Nunca `claude mcp add` con el secret en la línea de comandos, y nunca pidas un secret en el chat.
5. **Todo lo generado** para un tenant va dentro de su carpeta; un subdirectorio por desarrollo con su `README.md`.
6. **Nomenclatura obligatoria:** todo objeto nuevo sigue `referencias/nomenclatura.md` (norma v2), o `<alias>\docs\nomenclatura.md` si el tenant tiene convención propia, que prevalece. Valida cada nombre técnico antes de generar el CSN. Si el usuario pide un nombre no conforme, avisa y propone el correcto. Los objetos anteriores a la v2 no se renombran (nombre técnico inmutable).
7. **No inventar formatos.** Si un tipo de objeto o anotación no tiene ejemplo validado en `referencias/csn/` ni en el tenant, exporta uno existente con `read` y replícalo.

## Nomenclatura v2 (resumen; la norma completa está en `referencias/nomenclatura.md`)
- Estructura: `[Capa][Tipo][Variante]_[Origen/Área]_[Objeto]_[NN]` → p. ej. `3VR_FI_SALDOS`, `4VF_FI_SALDOS`, `5AM_FI_BALANCE`.
- Capas: 1 Inbound · 2 Harmonization · 3 Propagation · 4 Reporting · 5 Consumo (AM).
- Códigos: tablas `TR/TF/TD/TT/TH`, `RT`, vistas `VR/VF/VD/VT/VH`, `AM`, `IL`, `ER`, `RF`, `DF`, `TRF`, `TC`, `DAC`.
- Excepción: las Task Chains van **sin dígito de capa** → `TC_<ÁREA>_<OBJETO>`.
- Capa 1 usa sistema origen (`ECC`, `BW`, `S4H`, `S4C`); capas 2-5 usan área (`FI`, `CO`, `OPS`, `COM`, `HR`…).
- Solo mayúsculas, números y `_`; sin prefijo `SAP`; la variante debe coincidir con el semantic usage (VF ↔ Fact, VR ↔ relational…).
- Business name legible con espacios; columnas nuevas ≤ 30 caracteres. Si la capa o el área no están claras, pregunta.

## CLI de SAP Datasphere (`@sap/datasphere-cli`)
- Node.js **20–24** (con 26 avisa de versión no soportada). En Windows el ejecutable es `datasphere.cmd` (normalmente en `%APPDATA%\npm`). Si no se encuentra, usa esa ruta completa.
- Objetos: `datasphere objects <tipo> <list|read|create|update|delete> --space <ESPACIO> --host <HOST>`
  - tipos: `local-tables`, `remote-tables`, `views`, `analytic-models`, `replication-flows`, `transformation-flows`, `task-chains`, `data-flows`, `data-access-controls`
  - `read --technical-name <X> --output <fichero.json>` · `create --file-path <fichero.json>` · `update --technical-name <X> --file-path <fichero.json>`
  - Respuesta correcta de create/update: `"Saved and deployed '<X>' in '<ESPACIO>'"`
- Otros: `datasphere spaces list`, `datasphere dbusers list --space <ESPACIO>`
- `objects <tipo> list` devuelve como mucho 25 objetos sin `--top`, y 200 por página con `--top`: pagina con `--top 200`/`--skip` para inventarios completos.
- Ejecuta comandos con salida JSON y guárdala en la carpeta del desarrollo cuando sea relevante (`log_*.txt`, `ref\`).

## Formato CSN validado (ver `referencias/csn/`)
- **Índice de ejemplos:** `referencias/csn/README.md` — un ejemplo por tipo de objeto, con su estado (**validado** o **sin probar**) y dónde va cada pieza. Antes de crear un objeto, parte del ejemplo de su tipo.
- **Vista Fact (SQL):** `@ObjectModel.modelingPattern {#: ANALYTICAL_FACT}`, `@ObjectModel.supportedCapabilities [{#: ANALYTICAL_FACT}]`, `@DataWarehouse.consumption.external: true`, `@DataWarehouse.sqlEditor.query` con el SQL; `elements` tipados (copia tipos y etiquetas del CSN origen); `query` en CXN (`SELECT.from.ref`, `columns` con `ref`/`as`/`xpr` para CASE, `where`). Medidas: `@Analytics.measure: true` y `@Aggregation.default {#: SUM}`.
- **Modelo analítico:** `@ObjectModel.modelingPattern ANALYTICAL_CUBE`, `@DataWarehouse.editorType DWCQueryModelEditor`, `query.SELECT` con `ref [VISTA, campo]` y `businessLayerDefinitions` (`version 1.7.4`) con atributos `FactSourceAttribute` y medidas `FactSourceMeasure`.
- **Vista gráfica:** CSN normal (CXN, sin `sqlEditor.query`) + `editorSettings.<VISTA>` con `editor.default GRAPHICALVIEWBUILDER` y `uiModel` (JSON en texto con nodos, elementos encadenados y símbolos). Genérala con la librería `referencias/csn/vista_grafica.py`: copia `ejemplo_vistas_graficas_gen.py` como `gen.py` del desarrollo, cambia su `sys.path.insert` para que apunte a la carpeta `referencias/csn` del plugin (ruta absoluta) y adapta la configuración. Semánticas validadas: relacional, texto (con el texto asignado a la clave), dimensión (asociación de texto + jerarquía padre-hijo) y fact (medidas, medida calculada, asociación a dimensión). Nodos validados: filtro, proyección, calculadas, **join, agregación y unión**, con varios orígenes (forma grafo, `cfg["nodos"]`). Sin ejemplo todavía: parámetros de entrada, vistas sobre vistas con parámetros, distinct, orígenes que son vistas, semántica Hierarchy independiente y jerarquía con directorio.
- Un ejemplo **sin probar** se usa primero en un espacio de pruebas; si funciona, pide al responsable del plugin que lo marque como validado.
- **Sin ejemplo todavía:** variables del AM. Pide al usuario que cree una en el editor, expórtala y replica.
- Columnas de contenido SAP: la API OData muestra `_SAP_1_X`; en CSN/SQL el nombre real es `/SAP/1_X` (entre comillas dobles).
- El generador `referencias/csn/ejemplo_gen.py` (vista Fact + AM) es el patrón: copiarlo al desarrollo y adaptarlo.

## Consultar datos
- **Con MCP** (servidor `sap-datasphere-<alias>` del plugin `sap-bdc-datos`: inetum-bdc ya viene; los clientes se conectan con `/sap-bdc-datos:conectar`): antes de usarlo, `test_connection` y comprueba que `base_url` coincide con `DSP_HOST` del tenant activo. Herramientas útiles: `get_space_assets`, `get_relational_entity_metadata`, `query_relational_entity`, `query_analytical_data`, `smart_query` (`mode=relational`, `limit` hasta 50000, agrega en cliente; filtros OData con `ne`, no `<>`).
- **Objetos con parámetros** (input parameters o variables de un modelo analítico): primero `get_asset_variables` (dice cuáles hay y cuáles son obligatorios); después `query_analytical_data` / `query_relational_entity` con `parameters` = `{"P_X": "valor"}` y `entity_set`/`entity_name` = nombre técnico del objeto. **La API OData solo admite valores únicos:** si el modelo tiene una variable de selección múltiple, rango o intervalo, Datasphere responde 400 (*Invalid value*). En ese caso no se puede consultar por MCP: propone una copia del modelo para consumo con esa variable de valor único (con confirmación) o consultar una vista persistida equivalente.
- El MCP **solo ve objetos con Expose for Consumption**. Las tablas locales no se exponen: propone crear una vista de exploración expuesta encima (con confirmación).
- **No consultes datos** de vistas no persistidas construidas sobre tablas remotas grandes (federación): avisa y propone persistir o filtrar antes.
- **Sin MCP:** el CLI no consulta datos. Explica la limitación y ofrece instalar `sap-bdc-datos` (inetum-bdc y clientes) o trabajar solo con definiciones.

## Checklist de análisis antes de diseñar un modelo
Volumen total · claves y duplicados · registros replicados por ledger/versión/categoría (no sumar entre sí) · cómo distinguir real/plan · cobertura de dimensiones (porcentaje informado) · signos y cuadres (asientos que suman 0) · monedas (local vs global para totales entre sociedades) · rango de fechas/ejercicios. Presenta hallazgos con cifras y la propuesta antes de generar CSN.

## Documentación
- Al terminar un desarrollo, deja `README.md` en su carpeta: objetivo, objetos creados, decisiones, validación (tabla de cuadre) y pendientes.
- Documentos con **formato Inetum** (Word): usa `referencias/documentos/` (librería `inetum_docx.py` con la guía del equipo como plantilla). No vuelvas a analizar la plantilla. Al revisar el resultado, renderiza solo 2 o 3 páginas.
- Los aprendizajes del tenant van a `<alias>\docs\aprendizajes.md`. Si sirven a todo el equipo, propón añadirlos al `conocimiento.md` del tenant en el plugin.
