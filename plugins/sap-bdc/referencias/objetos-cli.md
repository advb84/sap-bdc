# Trabajar con objetos CLI sin ejemplo incluido

1. **Descubre la capacidad.** Ejecuta python "<REF>/capacidades_cli.py" para listar familias o añade su nombre técnico, por ejemplo er-models, para ver solo sus operaciones. La ayuda es local y se guarda por versión e instalación del CLI. Usa --refrescar si necesitas volver a comprobarla. Una operación anunciada no acredita permisos, formato CSN ni compatibilidad del subtipo.
2. **Objeto existente.** Con permiso de lectura, exporta el objeto exacto con read, indicando el host y espacio autorizados. Conserva la exportación, modifica una copia y revisa el diff. Evita trasladar comentarios o archivos de otros desarrollos al contexto.
3. **Objeto nuevo.** Prefiere un ejemplo validado del mismo subtipo y variante. Si falta, busca con un listado acotado y exporta un objeto equivalente autorizado del mismo tenant. Si no hay ninguno, usa una especificación oficial que cubra la operación y el subtipo. Si sigue faltando el formato, avanza con el diseño y las dependencias, e indica qué pieza mínima debe exportarse del editor. No infieras la estructura de otro subtipo.
4. **Registra la evidencia.** Distingue la operación anunciada, la lectura verificada y la escritura validada en pruebas. Si el validador local no cubre esa familia, registra el alcance pendiente. Las escrituras, incluidas las pruebas de creación, necesitan confirmación explícita de la persona y siguen el flujo normal de revisión y comprobación posterior.

El catálogo de capacidades no cambia los tipos exportados por el inventario de espacios.
