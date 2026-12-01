---
name: fuentes-afo
description: Inventario de libros de SAP Analysis for Office (AFO). Dada una carpeta (o un libro), lee los .xlsx/.xlsm sin abrir Excel ni conectarse a ningún sistema y saca a qué fuentes apunta cada libro (vistas o modelos de SAP Datasphere con su espacio, queries de BW, SAC), con variables y fecha de refresco. Opcionalmente cruza el resultado con el inventario de un tenant de Datasphere y lo documenta. Úsala cuando el usuario pregunte a qué modelos, vistas o queries apuntan sus AFO, o quiera documentar o migrar informes AFO.
---

# Fuentes de los libros AFO

Argumentos: `$ARGUMENTS` (vacío, o la ruta de una carpeta o de un libro).

**Solo lee ficheros locales.** No abre Excel, no refresca los informes y no consulta Datasphere, BW ni SAC. Vale para cualquier cliente y tenant.

## 1. Leer los libros
1. Si `$ARGUMENTS` no trae una ruta existente, **pregunta la carpeta** donde están los libros AFO (puede tener subcarpetas).
2. Si la carpeta está en OneDrive o SharePoint sincronizado, recuerda que OneDrive tiene que estar abierto. Si el script da «The cloud file provider is not running», pide a la persona que abra OneDrive (o marque la carpeta como «Mantener siempre en este dispositivo») y vuelve a probar.
3. Ejecuta:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/referencias/afo/fuentes_afo.py" "<carpeta>" "<salida>\fuentes_afo"
   ```
   `<salida>`: si la persona trabaja con un tenant del workspace, `<workspace>\<alias>\docs\afo\`; si no, la propia carpeta de los libros (pregunta si prefiere otra). Deja `fuentes_afo.json`, `.csv` (para Excel) y `.md` (resumen).

## 2. Presentar
Lee `fuentes_afo.md` y presenta en pocas líneas:
- Libros leídos, cuántos son AFO y cuántas fuentes distintas.
- Tabla **fuente → libros**, agrupada por origen (Datasphere con espacio, BW, SAC).
- Hallazgos: libros que aún apuntan a **BW** (candidatos a migrar si existe el equivalente en Datasphere), nombres de libro que no casan con su fuente (p. ej. un informe de gasto apuntando a una vista de ingresos), versiones duplicadas del mismo libro y libros con error.

## 3. Cruzar con Datasphere (opcional, si la persona quiere)
Pregunta el **tenant** (carpetas del workspace con `tenant.cmd`). Para cada fuente Datasphere:
- Comprueba que el objeto existe: la copia actual del inventario (ruta devuelta por `${CLAUDE_PLUGIN_ROOT}/referencias/gestionar_inventario.py actual <espacio>`) o `datasphere objects views list --space <ESPACIO> --top 200 --host <HOST>` (solo lectura).
- Marca las fuentes que ya no existen y, si se quiere, los objetos expuestos del espacio que ningún AFO usa (con la advertencia de que solo se conocen los libros leídos).
Para documentar el linaje de esas vistas en Word, sigue con `/sap-bdc:documentador`, pasando como objetos raíz las vistas encontradas y el CSV de AFO como contexto, de modo que el documento muestre **libro AFO → vista → linaje**.

No guardes en `${CLAUDE_PLUGIN_ROOT}` nada del cliente: los resultados van al workspace o a la carpeta que diga la persona.
