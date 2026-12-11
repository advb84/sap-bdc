---
name: limpieza
description: Inventario local de limpieza para cualquier tenant y espacio de SAP Datasphere. Detecta objetos sin consumidores observados, errores estructurales y estados de despliegue explícitos. Genera CSV y recomendaciones. No realiza operaciones en SAP.
---

# Limpieza de objetos Datasphere

1. Identifica el alias, nombre técnico del espacio y, si el usuario lo pide, otros espacios del mismo tenant para buscar consumidores. Pregunta si hay ambigüedad. Usa copias locales. Si falta el inventario, indica que puede generarse con la skill de inventario previa autorización de lectura. El comando de limpieza trabaja sin conexión.
2. Deja que Python localice los CSN en cada espacio elegido. Reutiliza la carpeta csn y los archivos de exportación identificables por sufijos de lectura o despliegue. Contrasta los conflictos con --csn seguido del espacio y de una carpeta de exportaciones confirmada. No uses Glob, Grep o Read para recorrer los CSN. Si falta evidencia, informa cuántos objetos faltan y agrupa la propuesta de lecturas por familia y espacio. No descargues nada durante este comando. Para lecturas adicionales respeta el alcance autorizado expresamente y empieza por las definiciones pertinentes al objetivo.
3. Ejecuta este comando una vez y conserva la salida compacta:

    python "<referencias>/inventario_limpieza.py" "<workspace>" "<alias>" "<espacio>" --salida "<carpeta-nueva-de-informe>"

   Repite --consumidores <espacio> por cada espacio adicional. El script guarda resumen.json, inventario.json e inventario.csv.
4. Omite el subagente si los conteos y las recomendaciones del script bastan. Si necesitas interpretación, pasa al agente sap-bdc:limpieza-objetos la ruta de resumen.json y, solo para aclarar hallazgos concretos, los fragmentos pertinentes de inventario.json. Presenta las cantidades, la cobertura por espacio, las acciones recomendadas y la ruta del CSV.
5. Presenta «sin consumidores detectados en el alcance revisado» y señala que no se auditaron consumidores externos. Conserva los casos ambiguos y las dependencias sin resolver. El validador local aporta evidencia estructural limitada. Deriva al revisor los CSN que requieran análisis. Cualquier modificación, despliegue o retirada pertenece a un encargo separado con confirmación explícita.
