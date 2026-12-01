---
name: revisor
description: Revisor de CSN de SAP Datasphere. Sin argumentos pregunta en qué tenant, espacio y desarrollo revisar; con una ruta de desarrollo (o un alias) empieza desde ahí. Lanza el agente revisor-csn (solo lectura) sobre los JSON del desarrollo, guarda su informe en la carpeta del desarrollo y propone correcciones sin desplegar nada. Úsala cuando el usuario pida revisar un desarrollo, unos CSN o un JSON antes de crearlos o actualizarlos en el tenant.
---

# Revisor de CSN

Argumentos: `$ARGUMENTS` (vacío, un alias de tenant o la ruta de una carpeta de desarrollo).

**No despliega nada.** El agente solo lee; tú solo escribes el informe en la carpeta del desarrollo y, si la persona da su OK, correcciones en los ficheros locales. Crear o actualizar en Datasphere sigue el flujo C/D de la skill `sap-bdc:datasphere`, con su confirmación.

Workspace: `C:\Claude\tenants` (o el directorio de trabajo, si tiene `CLAUDE.md` y carpetas de tenant).

## 1. Elegir qué revisar
Si `$ARGUMENTS` es una ruta existente con `.json`, salta al paso 2. Si no:
1. **Tenant:** lista las carpetas del workspace con `tenant.cmd` (salvo `_plantilla`) y **pregunta en cuál** (AskUserQuestion). Si `$ARGUMENTS` es un alias que existe, úsalo sin preguntar.
2. **Espacio:** lista `<ALIAS>\espacios\*` (salvo las que empiezan por `_`), ordenadas por la fecha de su desarrollo más reciente, y pregunta cuál.
3. **Desarrollo:** lista las subcarpetas del espacio que tienen `.json` en su raíz (salvo `inventario`, `ref` y `consultas`), de la más reciente a la más antigua, con su fecha y el número de JSON. Pregunta cuál o cuáles (multiSelect). Si no hay ninguna, dilo y para.

## 2. Revisar
Para cada desarrollo elegido:

1. Si el encargo permite guardar el informe y abarca toda la carpeta, registra las huellas asociadas antes de revisar con `python "<referencias>/csn/alcance_revision.py" "<desarrollo>" --guardar "<desarrollo>/revision_csn_<fecha>.huellas"`. Usa el mismo nombre base para el informe. Si vas a usar un inventario, resuelve antes su copia local con el modo `actual` de `gestionar_inventario.py` para ese espacio. Incluye `--inventario "<ruta de la copia>"`. Si cambian los ficheros durante la revisión, invalida esa comparación y vuelve a comprobar el alcance afectado.
2. Resuelve `${CLAUDE_PLUGIN_ROOT}/referencias` en el llamador. Con un Python 3 disponible ejecuta `python "<referencias>/csn/validar_csn.py" "<ruta>" --resumen` localmente. Si hay inventario de ese alcance, añade `--inventario "<ruta de la copia>"`. El resumen distingue evidencias, incidencias y muestras acotadas. El código 1 indica hallazgos estructurales. Si Windows obligó a adaptar el nombre de una exportación, valida ese fichero por separado con `--objeto-principal "<nombre interno>"`, después de confirmar el nombre en el CSN. Si Python falta o la ejecución falla, pasa la incidencia al agente para revisión manual.
3. Lanza **`sap-bdc:revisor-csn`** con carpeta, alias, espacio, workspace, ruta absoluta de referencias y resultados del validador, incluidos recuentos, diagnósticos y evidencia estructural. Si el encargo requiere inventario, pasa al agente la misma copia local usada por el validador. Resuélvela una vez por pasada y espacio, antes de calcular huellas o validar. El agente conserva las comprobaciones de nomenclatura, dependencias, semántica y seguridad. Si son varios desarrollos, puedes lanzar sus agentes a la vez.
4. Si el validador devuelve código 1 con errores estructurales pendientes, asigna ⛔ al fichero y al informe del conjunto. Si el agente devuelve otro veredicto, corrígelo al presentar el informe. Exige una nueva validación satisfactoria del fichero antes de continuar hacia la confirmación de escritura.

## Segunda revisión
- Si existe un informe previo con sus huellas, compara con `python "<referencias>/csn/alcance_revision.py" "<desarrollo>" --comparar "<informe anterior>.huellas"`. Si la revisión previa usó inventario, resuelve y pasa la copia actual de ese mismo espacio con `--inventario`. Envía al agente el informe previo, la clasificación de cambios, los archivos afectados y la evidencia nueva en el mismo encargo. Si falta evidencia, amplía el alcance antes de aprobar. Si faltan huellas o el alcance es incierto, aplica la revisión ordinaria.
- Si solo cambió la geometría, valida los CSN tocados y revisa sus enlaces y el aspecto puntual. Si hay cambios de lógica, incluye los posibles dependientes. Cambios en referencias, archivos añadidos o retirados, inventario o reglas obligan a revisar el contexto afectado.
- Reutiliza únicamente conclusiones previas que sigan respaldadas por la misma evidencia. Conserva avisos, errores y comprobaciones pendientes que no se hayan resuelto. Vuelve a pedir el OK antes de escribir en SAP.

## 3. Guardar y presentar
1. Guarda cada informe tal cual en `<desarrollo>\revision_csn_<AAAA-MM-DD>.md` (si existe, añade `_<HHMM>`).
2. Presenta un resumen por desarrollo: veredicto (✅/⚠️/⛔), errores y avisos (uno por línea, con su corrección) y el orden de creación propuesto. Las notas solo si aportan.
3. Si hay errores o avisos, **ofrece corregirlos** en los ficheros locales del desarrollo (los JSON y, si los hay, `gen.py` o el README), con el OK de la persona. Después de corregir, aplica la segunda revisión y guarda el nuevo informe.
4. Si el veredicto es ✅ o ⚠️ y la persona quiere desplegar, sigue el flujo C (paso 7) o D de `sap-bdc:datasphere`, con su confirmación.
