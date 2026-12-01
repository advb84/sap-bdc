# Workspace SAP Datasphere — equipo SAP BDC de Inetum

Workspace del plugin **`sap-bdc`**. Idioma de trabajo: español.

- Para cualquier tarea con SAP Datasphere usa la skill **`sap-bdc:datasphere`**: contiene los flujos (alta de tenant, inventario, desarrollo, modificación, borrado), el acceso a las referencias del equipo según el encargo.
- Un tenant por carpeta (`<alias>\tenant.cmd`, sin credenciales); un espacio por subcarpeta (`<alias>\espacios\<ESPACIO>\`); un directorio por desarrollo con su `README.md`.

## Reglas que se aplican siempre
1. Tenant y espacio explícitos; si hay varios tenants y no está claro, pregunta.
2. **Todo comando del CLI lleva `--host <DSP_HOST>`** del tenant activo.
3. **Lectura libre, escritura con confirmación:** antes de cambiar el estado en SAP, muestra qué cambia, tenant, espacio y fichero si aplica. Espera un OK explícito que cubra la operación, incluida la ejecución o programación de cadenas.
4. **Nunca guardes credenciales** en ficheros, logs ni salidas. El login lo hace la persona con `<alias>\scripts\login.cmd`.
5. **Producción:** práctica del equipo: ajustar una copia, validar con un informe SAC sobre la copia, aplicar al original y borrar la copia.
6. Todo objeto nuevo sigue la **norma de nomenclatura v2** (o `<alias>\docs\nomenclatura.md` si el cliente tiene la suya) y se valida antes de generar el CSN.

<!-- Añade debajo las notas propias de este workspace. -->
