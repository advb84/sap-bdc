---
name: limpieza
description: Inventario local de limpieza para cualquier tenant y espacio de SAP Datasphere. Detecta objetos sin consumidores observados, errores estructurales y estados de despliegue explícitos. Genera CSV y recomendaciones. No realiza operaciones en SAP.
---

# Limpieza de objetos Datasphere

1. Identifica el alias, nombre técnico del espacio y, si el usuario lo pide, otros espacios del mismo tenant para buscar consumidores. Pregunta si hay ambigüedad. Usa copias locales. Si falta el inventario, indica que puede generarse con la skill de inventario previa autorización de lectura. El comando de limpieza trabaja sin conexión.
2. Usa la copia activa del inventario y exportaciones del espacio. El script busca en la carpeta csn del espacio. Si las exportaciones están en otra carpeta dentro de ese espacio, pasa la opción --csn seguida del espacio y su carpeta. Usa archivos nombrados con el nombre técnico exacto del objeto, de una sola revisión.
3. Ejecuta este comando una vez y conserva la salida compacta:

    python "<referencias>/inventario_limpieza.py" "<workspace>" "<alias>" "<espacio>" --salida "<carpeta-nueva-de-informe>"

   Repite --consumidores <espacio> por cada espacio adicional. El script guarda resumen.json, inventario.json e inventario.csv.
4. Si necesitas interpretación, pasa al agente sap-bdc:limpieza-objetos la ruta de resumen.json y, solo para aclarar hallazgos concretos, los fragmentos pertinentes de inventario.json. Presenta las cantidades, la cobertura por espacio, las acciones recomendadas y la ruta del CSV.
5. Presenta «sin consumidores detectados en el alcance revisado» y señala que no se auditaron consumidores externos. Conserva los casos ambiguos y las dependencias sin resolver. El validador local aporta evidencia estructural limitada. Deriva al revisor los CSN que requieran análisis. Cualquier modificación, despliegue o retirada pertenece a un encargo separado con confirmación explícita.
