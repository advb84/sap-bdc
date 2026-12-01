# Preparar una cadena de persistencia

`generar_task_chain.py` crea localmente un CSN de task chain v2 con una vista que se persiste al final. Las tareas previas se ejecutan en paralelo. Con dos o más tareas, el nodo AND espera a que todas terminen correctamente antes de persistir la vista. Guarda el CSN en la carpeta del desarrollo y pásalo por `validar_csn.py` y el revisor. El generador rechaza sobrescribir un fichero existente.

## Elegir las tareas previas

- Para persistir una vista cuyos orígenes están al día, basta el paso `VIEWS/PERSIST` del ejemplo distribuido.
- Para ejecutar flujos de réplica antes de persistir, usa `--flujo` una vez por flujo. Verifica que el flujo puede ejecutarse como tarea de carga programada.
- Para tablas remotas, comprueba el estado efectivo de cada tabla en el monitor. Incluir una tabla en tiempo real en una cadena puede convertirla en réplica por lotes al ejecutarse. Para conservar tiempo real, deja su réplica fuera de la cadena. [Monitor de task chains de SAP](https://help.sap.com/docs/SAP_DATASPHERE/be5967d099974c69b77f4549425ca4c0/4142201ec1aa49faad89a688a2f1852c.html)
- Para una tabla snapshot, reutiliza un paso **confirmado como replicación snapshot** en una cadena exportada del mismo entorno o de uno cuya compatibilidad esté comprobada. Revisa el paso en el editor o en una referencia con su operación documentada. La forma del JSON por sí sola puede corresponder a otra acción. Guarda el ejemplo exportado en `ref/` con el ID del nodo y el modo observado. Si falta, busca primero una cadena existente con permiso de lectura. El asistente puede preparar un borrador de referencia en el editor con autorización de escritura si la búsqueda no encuentra ninguno.

## Generar el fichero

Desde la carpeta del desarrollo:

```powershell
python "<referencias>/csn/generar_task_chain.py" --nombre TC_FI_SALDOS --etiqueta "Actualizar saldos" --vista 3VR_FI_SALDOS
```

Para añadir flujos previos, agrega `--flujo <NOMBRE>` por flujo. Para tablas snapshot, agrega `--tabla-snapshot <NOMBRE>` por tabla y una vez `--referencia-snapshot ref/<cadena-exportada>.json --nodo-snapshot <ID>`. El generador copia el identificador de operación del nodo de referencia y sustituye solo el objeto. Si el paso exportado contiene campos que el generador no admite, revisa su formato antes de seguir.

## Despliegue, ejecución de prueba y programación

Presenta primero el tenant, espacio, CSN, orden de ejecución, hora, zona horaria y propietario. Para una cadena existente guarda la definición desplegada antes de actualizar. Ejecuta las operaciones autorizadas con el host explícito del tenant. Prueba la cadena con el horario aún inactivo y revisa el resultado de cada tarea y de la persistencia.

Programa desde el monitor de integración con una sesión autorizada, o usa una vía oficial equivalente si se ha comprobado que está disponible en ese entorno. Confirma los permisos y el consentimiento de programación del propietario. Verifica después la próxima ejecución, su zona horaria y cómo pausar el horario. La hora programada inicia la cadena. Los datos nuevos se sirven al completar la persistencia. [Programación nativa de SAP](https://help.sap.com/docs/SAP_DATASPHERE/be5967d099974c69b77f4549425ca4c0/7c11059ed3314e1fb753736b7867512c.html)
