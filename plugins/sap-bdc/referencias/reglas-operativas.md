# Reglas operativas de SAP Datasphere

## Al empezar cualquier tarea
1. **Tenant:** identifica la carpeta `<alias>` con la que se trabaja. Si el usuario no lo dice y hay más de uno, pregunta. Lee su `tenant.cmd`. Si el workspace no existe todavía, propone ejecutar `/sap-bdc:init`.
2. **Espacio:** identifica el espacio técnico (mayúsculas). Si no existe `<alias>\espacios\<ESPACIO>\`, créalo al primer uso.
3. **Contexto:** localiza en `<alias>\docs\` y en el conocimiento compartido del tenant los apartados aplicables al objeto, espacio u operación. Para antecedentes, busca primero por nombre técnico, dependencia o proceso en los README del espacio activo con Grep. Lee únicamente las coincidencias pertinentes y trabaja dentro de la carpeta del tenant seleccionado. Incluye el README del desarrollo actual cuando exista y afecte al alcance.
4. **Entorno:** si vas a operar en SAP por CLI y es la primera operación de la sesión, comprueba `datasphere --version` y `datasphere spaces list --host <DSP_HOST>`. Si falla la autenticación, pide al usuario que ejecute `<alias>\scripts\login.cmd` (requiere navegador y SSO; no lo hagas tú).

## Reglas obligatorias
1. **Todo comando del CLI lleva `--host <DSP_HOST>`** del tenant activo. Nunca dependas del host por defecto ni del último login.
2. **Lectura libre, escritura con confirmación.** `list` y `read` se ejecutan sin preguntar. Antes de una operación que cambie el estado en SAP (incluidas `create`, `update`, `delete` y las ejecuciones de task chains), muestra qué va a ocurrir, tenant, espacio y fichero si aplica. Espera un OK explícito que cubra esa operación.
3. **Producción:** no modificar objetos originales directamente. Práctica del equipo: ajustar una copia, validar con un informe SAC sobre la copia, aplicar al original y borrar la copia. Desarrollos nuevos solo en capa de modelado.
4. **Credenciales:** nunca en ficheros del workspace, logs ni salidas. El CLI las pide en el login. Las del MCP van siempre cifradas con el plugin `sap-bdc-datos`: las de inetum-bdc las guarda Claude Code y las de los clientes, el Administrador de credenciales de Windows (`/sap-bdc-datos:conectar`). Nunca `claude mcp add` con el secret en la línea de comandos, y nunca pidas un secret en el chat.
5. **Todo lo generado** para un tenant va dentro de su carpeta; un subdirectorio por desarrollo con su `README.md`.
6. **Nomenclatura obligatoria:** todo objeto nuevo sigue `referencias/nomenclatura.md` (norma v2), o `<alias>\docs\nomenclatura.md` si el tenant tiene convención propia, que prevalece. Valida cada nombre técnico antes de generar el CSN. Si el usuario pide un nombre no conforme, avisa y propone el correcto. Los objetos anteriores a la v2 no se renombran (nombre técnico inmutable).
7. **No inventar formatos.** Si un tipo de objeto o anotación no tiene ejemplo validado en `referencias/csn/` ni en el tenant, exporta uno existente con `read` y replícalo.
