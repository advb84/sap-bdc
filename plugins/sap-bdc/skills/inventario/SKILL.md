---
name: inventario
description: Consulta, actualiza o compara el inventario de un espacio de SAP Datasphere. Úsala cuando la persona pregunte qué objetos constan en una exportación, quiera refrescar la copia local o ver cambios desde la anterior. La actualización implica solo lecturas en SAP y escritura de una nueva copia local.
---

# Inventario de un espacio de Datasphere

Argumentos: `$ARGUMENTS` (opcionalmente `actualizar` o `cambios`, tenant y espacio).

Lee directamente `${CLAUDE_PLUGIN_ROOT}/referencias/reglas-operativas.md`. Identifica el alias y el espacio técnico. Usa la selección explícita de la persona o el contexto inequívoco de la sesión. Si hay ambigüedad, pregunta. Usa la ruta real `<workspace>/<alias>/espacios/<espacio>`. Las herramientas están en `${CLAUDE_PLUGIN_ROOT}/referencias` (en adelante, `<REF>`).

## Consultar — modo por defecto

Ejecuta `python "<REF>/resumir_inventario.py" "<ruta del espacio>"`. Si preguntan por un objeto concreto, añade `--objeto <nombre técnico>`. Informa de los conteos, la fecha de la copia y, si aplica, del antecedente encontrado. Las fechas en metadatos están en UTC. Una exportación antigua sin metadatos queda con fecha desconocida. Los tipos faltantes no cuentan como cero.

Usa el resumen para responder. Abre un archivo original únicamente si se necesita el listado completo, nombres adicionales o campos que el resumen no muestra. Para localizar los archivos originales, `python "<REF>/gestionar_inventario.py" actual "<ruta del espacio>"` da la carpeta activa. Solo con una exportación no se puede certificar qué está desplegado ahora ni qué está expuesto.

## Actualizar — solo cuando se pide refrescar desde SAP

1. Confirma la identidad del tenant y espacio a partir del encargo antes de ejecutar. Si se pidió trabajo offline, mantén el modo de consulta.
2. Ejecuta `python "<REF>/gestionar_inventario.py" actualizar "<ruta del espacio>"`. El script lee `DSP_HOST` de `tenant.cmd` del tenant seleccionado y pagina con el CLI por cada tipo. No ejecuta escrituras en SAP. Al terminar publica una copia local fechada. Si falla algún tipo o página, conserva la copia anterior. Comunica el fallo y, si es de sesión, pide a la persona el login habitual. Evita rehacer la descarga solo para resumirla.
3. Ejecuta `resumir_inventario.py` para presentar el resultado. Si hay una copia anterior completa, usa también el modo cambios. El inventario anterior a esta skill sigue disponible como legado con fecha desconocida.

## Cambios — solo local

Ejecuta `python "<REF>/gestionar_inventario.py" cambios "<ruta del espacio>"`. Muestra las dos fechas y los conteos de altas, bajas y modificaciones por tipo. La salida limita las muestras; si se pidió el detalle completo, lee la copia correspondiente. Si falta una de las dos copias completas, indícalo. Las diferencias cubren únicamente los campos exportados por el CLI. Para verificar cambios internos de una consulta, join o medida hace falta el CSN del objeto.
