---
name: documentador
description: Documentador de modelos de SAP Datasphere. Pregunta en qué tenant, espacio y qué documentar (un desarrollo, un objeto con su linaje o un flujo), descarga las definiciones con el CLI (solo lectura), lanza el agente documentador-dsp y genera un Word con el formato Word elegido para ese tenant, diagramas EDITABLES y la evaluación frente a las buenas prácticas de SAP. Genera PDF solo si se solicita. Úsala cuando el usuario pida documentar un modelo, un flujo, un desarrollo o un espacio de Datasphere.
---

# Documentador de modelos

Argumentos: `$ARGUMENTS` (vacío, un alias de tenant, o un alias y un objeto).

**No toca el tenant:** solo `read` y `list` del CLI. Escribe únicamente en la carpeta de documentación del workspace.

Workspace: `C:\Claude\tenants` (o el directorio de trabajo, si tiene `CLAUDE.md` y carpetas de tenant). Referencias: `${CLAUDE_PLUGIN_ROOT}/referencias` (en adelante `<REF>`). Librería de documentos: `<REF>/documentos` (en adelante `<DOCS>`).

## 1. Elegir qué documentar
1. **Tenant:** lista las carpetas del workspace con `tenant.cmd` (salvo `_plantilla`) y **pregunta en cuál** (AskUserQuestion). Si `$ARGUMENTS` empieza por un alias existente, úsalo sin preguntar. Lee su `tenant.cmd` para el `DSP_HOST`.
2. **Espacio:** lista `<ALIAS>\espacios\*` (salvo las que empiezan por `_`) y pregunta cuál.
3. **Alcance** (AskUserQuestion):
   - **Un desarrollo** (carpeta del espacio con `.json`): se documentan sus CSN y los de `ref\`.
   - **Un objeto y su linaje** (recomendado para flujos ya desplegados): pide el objeto raíz (un modelo analítico, una Fact o la vista que consumen los informes).
   - **Un tema** con varios objetos raíz (p. ej. «facturas B7»): pide los objetos.
   Pregunta también el **tema** del documento (título corto) y si incluir **consumidores** (objetos que usan los elegidos; requiere leer todas las vistas y modelos del espacio).

4. **Formato Word** (solo si vas a generar un documento): si todavía no lo indicó, pregunta «¿En qué formato Word quieres que lo documente?». Ofrece el formato del tenant si existe `<workspace>/<ALIAS>/docs/plantilla_word.docx`, un Word que la persona elija y el formato estándar de SAP BDC. Si elige otro Word, pide una ruta local o un archivo adjunto disponible en la sesión. No le pidas editar el Word ni añadir campos. Usa el archivo elegido en una copia de salida y limita el contenido al encargo. Si incluye información de otro proyecto que no debe llegar a la entrega, pide una plantilla en blanco del mismo formato antes de generar la versión final. No busques en otros tenants.


5. **Entrega:** si la persona no lo indicó, pregunta junto al formato «¿Quieres solo Word o también una copia en PDF?». Si ya eligió, respeta la elección. La ausencia de confirmación de PDF deja únicamente el Word.

Si solo piden cambiar el Word o regenerar una entrega desde un `spec.json` vigente, reutiliza ese spec y salta a «Generar el documento». Verifica que corresponda al tenant, tema y alcance elegidos. Si piden actualizar el contenido, vuelve a comprobar solo lo afectado. El archivo Word lo usa el generador local.

## 2. Reunir definiciones (solo lectura)
Si ya están disponibles los CSN del alcance, trabaja con ellos. Usa el CLI para obtener las definiciones que falten cuando la tarea requiera consultarlas en SAP.

Carpeta: `<ALIAS>\espacios\<ESPACIO>\documentacion\<tema_sin_espacios>\csn\`.
- **Objetos raíz y linaje hacia arriba** con el script del plugin (solo `read`; prueba los tipos y sigue las fuentes hasta las tablas, también en otros espacios):
  ```
  python "<DOCS>/descargar_linaje.py" <DSP_HOST> <ESPACIO> "<carpeta>\csn" <OBJ1> <OBJ2> <OTRO_ESPACIO.OBJ3> ...
  ```
  Ejecútalo en segundo plano si son más de 10 objetos (tarda unos segundos por objeto) y con `PYTHONIOENCODING=utf-8`. Deja `_tipos.json` con el espacio y el tipo de cada objeto. Las líneas «NO ENCONTRADO» de parámetros (`P_…`) o alias son normales; revisa las demás. Si un objeto raíz no aparece, puede estar en otro espacio: pásalo como `ESPACIO.objeto`.
- **Consumidores** (si se pidieron): pagina las vistas y modelos analíticos del espacio con `--top 200` y `--skip`, usando el host explícito del tenant. Descarga sus CSN y localiza las referencias a los objetos del tema antes de remitir ficheros al agente.
- Límite de 60 objetos: si se supera, dilo y pregunta cómo acotar.
- Si el CLI falla por sesión caducada, pide a la persona que ejecute `<ALIAS>\scripts\login.cmd` y espera.

## 3. Documentar
- Sobre la carpeta de CSN ejecuta `python "<DOCS>/resumir_linaje.py" "<carpeta>/csn"`. Para un informe técnico-funcional añade `--detalle` y guarda la salida una vez como `<carpeta>/evidencia_linaje.json`, fuera de `csn/`. Pasa su ruta al subagente. Para guardarlo redirige la salida al archivo desde la terminal, sin mostrarla en el chat. Añade `--raiz <nombre técnico>` por objeto raíz y `--consumidores` solo si se pidieron y sus CSN están disponibles. El resumen incluye fuentes locales, dependencias sin exportación e incidencias. Las referencias ambiguas se quedan sin asignar.
- Si el encargo pide únicamente las fuentes o el mapa estructural, responde con ese resumen y las dependencias sin comprobar. Termina ahí si el alcance queda cubierto. Si falla el resumen, inspecciona solo los CSN pertinentes.
- Si se pidió **documentación técnico-funcional**, lanza el agente **`sap-bdc:documentador-dsp`** (herramienta Agent) con: la carpeta `csn\`, el alias, el espacio, el tema, los objetos raíz, el workspace, la ruta absoluta de `<REF>`, la ruta del resumen de linaje y, si existe, `<ALIAS>\docs\`. No pegues el resumen ni los CSN en el encargo. Devuelve un bloque JSON (spec).
- Guarda el spec directamente, sin repetirlo en el chat, en `documentacion\<tema>\spec.json`. Si no es JSON válido o le faltan claves, pídele al agente que lo corrija (SendMessage) antes de seguir.
- Completa en el spec: `linea2` = «<Mes AAAA> · Versión 1.0» (o la siguiente si ya existe un documento), `ref_pie` = «Ref. Modelo <tema>», `fecha_csn` = fecha de la descarga. Fija `tenant` al alias ya elegido para resolver la plantilla correcta.

## 4. Generar el documento

Usa una opción de formato: `--workspace "<workspace>"` para la plantilla confirmada del tenant, `--plantilla "<ruta.docx>"` para un archivo puntual o `--estandar` para el formato incluido. Si desaparece la plantilla confirmada o falla su validación, pregunta antes de usar otro formato. Conserva el spec y reutilízalo al reintentar.

```
python "<DOCS>/generar_documento.py" "<carpeta>\spec.json" "<carpeta>\<ALIAS>_Modelo_<tema>_v<N>.docx" <opción_de_formato>
```
Necesita `python-docx` (si falta: `pip install --user python-docx`). Con Word instalado, actualiza el índice y los campos ejecutando `exportar_pdf.ps1 <ruta.docx> -SoloWord`. Ejecuta el mismo script sin `-SoloWord` únicamente si la persona eligió también PDF. Si el docx está abierto en Word, pide que lo cierren.

Comprueba que los títulos queden con el bloque siguiente, que las filas crezcan con el contenido y que el cuerpo no deje huecos por saltos heredados. Conserva los cambios de sección propios de la plantilla, como portada y contraportada. Si se generó PDF, comprueba a baja resolución la página del primer diagrama y una página con tablas. Si hay una caja cortada, ajusta sus etiquetas en el spec y regenera.


## 5. Presentar
Resumen en 5–8 líneas: objetos documentados, capas, resultado de buenas prácticas (críticos y mejorables con su código) formato Word usado y ruta del Word. Incluye la ruta del PDF si se pidió. Recuerda que **los diagramas son formas de Word**: se editan haciendo clic en la caja; para añadir una caja, copia y pega otra, y para unirla, *Insertar > Formas > Conector acodado* arrastrando de punto a punto.
No ofrezcas cambiar nada en el tenant; si la persona quiere aplicar una recomendación, sigue el flujo D de `sap-bdc:datasphere`.
