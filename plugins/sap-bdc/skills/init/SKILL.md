---
name: init
description: Prepara la carpeta actual como workspace de SAP Datasphere del equipo SAP BDC (CLAUDE.md con las reglas, plantilla de tenant). Úsala solo cuando el usuario pida inicializar o preparar el workspace.
disable-model-invocation: true
---

# Inicializar el workspace del equipo

Plantillas: `${CLAUDE_PLUGIN_ROOT}/plantillas/workspace` (en adelante, `<PLANTILLA>`) y `${CLAUDE_PLUGIN_ROOT}/tenants` (en adelante, `<TENANTS>`).

1. **Dónde:** el workspace es el directorio de trabajo actual. La ruta habitual del equipo es `C:\Claude\tenants`. Muestra la ruta actual y pide confirmación. Si el usuario prefiere otra carpeta, pídele que abra Claude Code en ella y vuelva a ejecutar `/sap-bdc:init`.
2. **Qué hay:** lista lo que ya existe. Si ya hay un `CLAUDE.md`, conserva las reglas y notas del workspace. Si contiene una importación directa de `referencias/reglas.md` del plugin, explica que carga la referencia completa en cada sesión. Propón quitar únicamente esa importación, comprobar que el fichero remite a la skill `sap-bdc:datasphere` y añadir esa remisión si falta. Aplica el cambio con el OK de la persona y guarda una copia del fichero anterior. Si existe `.claude\skills\datasphere-tenant` de una versión anterior, avisa que duplica la skill actual y espera un OK antes de retirarla.
3. **Copia** al workspace, sin sobrescribir ficheros existentes:
   - `<PLANTILLA>/CLAUDE.md`, `<PLANTILLA>/README.md` y `<PLANTILLA>/comprobar_entorno.cmd`
   - la carpeta `<PLANTILLA>/_plantilla`
4. **Comprueba el entorno** sin instalar nada: `node -v` (debe ser 20–24) y `datasphere --version`. Si falta algo, indica cómo instalarlo (`npm install -g @sap/datasphere-cli`) y deja que lo haga el usuario.
5. **Login:** si quiere empezar con un tenant, sigue el flujo de alta de `sap-bdc:datasphere` con su alias y sus URLs. La persona realiza el login del CLI en su terminal.
6. **Datos (opcional):** si quiere consultar datos desde Claude, recomiéndale instalar el plugin `sap-bdc-datos` y ejecutar `/sap-bdc-datos:configurar` y luego `/sap-bdc-datos:conectar <alias>`. Si el workspace tiene una carpeta `herramientas\` de versiones anteriores, avisa de que ya no hace falta (esas herramientas van ahora en `sap-bdc-datos`).

Resume al final qué se ha creado y qué queda pendiente.
