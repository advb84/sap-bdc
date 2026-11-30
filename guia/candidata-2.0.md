# Candidata SAP BDC 2.0

Base de comparación y rollback: `dc9ea84` (77 archivos, `sap-bdc` 1.9.0 y `sap-bdc-datos` 1.4.0). Candidata: `sap-bdc` 2.0.0-rc.1 y `sap-bdc-datos` 1.5.0-rc.1.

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
