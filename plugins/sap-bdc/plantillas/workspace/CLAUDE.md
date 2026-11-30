# Workspace SAP Datasphere — equipo SAP BDC de Inetum

Workspace del plugin **`sap-bdc`**. Idioma de trabajo: español.

- Para cualquier tarea con SAP Datasphere usa la skill **`sap-bdc:datasphere`**: contiene los flujos (alta de tenant, inventario, desarrollo, modificación, borrado), las reglas completas, los ejemplos CSN validados y la norma de nomenclatura v2.
- Un tenant por carpeta (`<alias>\tenant.cmd`, sin credenciales); un espacio por subcarpeta (`<alias>\espacios\<ESPACIO>\`); un directorio por desarrollo con su `README.md`.

## Reglas que se aplican siempre
1. Tenant y espacio explícitos; si hay varios tenants y no está claro, pregunta.
2. **Todo comando del CLI lleva `--host <DSP_HOST>`** del tenant activo.
3. **Lectura libre, escritura con confirmación:** antes de `create`, `update` o `delete` muestra qué cambia, tenant, espacio y fichero, y espera un OK explícito.
4. **Nunca guardes credenciales** en ficheros, logs ni salidas. El login lo hace la persona con `<alias>\scripts\login.cmd`.
5. **Producción:** práctica del equipo: ajustar una copia, validar con un informe SAC sobre la copia, aplicar al original y borrar la copia.
6. Todo objeto nuevo sigue la **norma de nomenclatura v2** (o `<alias>\docs\nomenclatura.md` si el cliente tiene la suya) y se valida antes de generar el CSN.

## Reglas completas del equipo
Se cargan desde la copia local del plugin (la instala `instalar.cmd`) y se actualizan con cada versión: estructura, reglas, nomenclatura v2, CLI, formatos CSN validados, consulta de datos con MCP, checklist de análisis y documentación.

@C:/Claude/plugins/inetum-sap-bdc/plugins/sap-bdc/referencias/reglas.md

<!-- Añade debajo las notas propias de este workspace. -->
