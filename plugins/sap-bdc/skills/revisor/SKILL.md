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
Para cada desarrollo elegido, lanza el agente **`sap-bdc:revisor-csn`** (herramienta Agent, `subagent_type: "sap-bdc:revisor-csn"`) con este encargo: *«Revisa el desarrollo de la carpeta <ruta> (tenant <ALIAS>, espacio <ESPACIO>). Workspace: <workspace>. Devuelve el informe con el formato indicado.»* Si son varios, lánzalos a la vez.

## 3. Guardar y presentar
1. Guarda cada informe tal cual en `<desarrollo>\revision_csn_<AAAA-MM-DD>.md` (si existe, añade `_<HHMM>`).
2. Presenta un resumen por desarrollo: veredicto (✅/⚠️/⛔), errores y avisos (uno por línea, con su corrección) y el orden de creación propuesto. Las notas solo si aportan.
3. Si hay errores o avisos, **ofrece corregirlos** en los ficheros locales del desarrollo (los JSON y, si los hay, `gen.py` o el README), con el OK de la persona. Después de corregir, vuelve a lanzar el agente y guarda el nuevo informe.
4. Si el veredicto es ✅ o ⚠️ y la persona quiere desplegar, sigue el flujo C (paso 7) o D de `sap-bdc:datasphere`, con su confirmación.
