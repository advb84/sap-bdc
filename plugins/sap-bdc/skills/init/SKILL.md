---
name: init
description: Prepara la carpeta actual como workspace de SAP Datasphere del equipo SAP BDC de Inetum (CLAUDE.md con las reglas, plantilla de tenant y el tenant inetum-bdc ya configurado). Úsala solo cuando el usuario pida inicializar o preparar el workspace.
disable-model-invocation: true
---

# Inicializar el workspace del equipo

Plantillas: `${CLAUDE_PLUGIN_ROOT}/plantillas/workspace` (en adelante, `<PLANTILLA>`) y `${CLAUDE_PLUGIN_ROOT}/tenants` (en adelante, `<TENANTS>`).

1. **Dónde:** el workspace es el directorio de trabajo actual. La ruta habitual del equipo es `C:\Claude\tenants`. Muestra la ruta actual y pide confirmación. Si el usuario prefiere otra carpeta, pídele que abra Claude Code en ella y vuelva a ejecutar `/sap-bdc:init`.
2. **Qué hay:** lista lo que ya existe. **No sobrescribas nada.** Si ya hay un `CLAUDE.md` (por ejemplo, el de la instalación manual v1.2, de unos 10 KB), no lo reemplaces sin permiso. Explícale al usuario que la plantilla es corta porque **importa las reglas completas** del plugin (`@C:/Claude/plugins/inetum-sap-bdc/plugins/sap-bdc/referencias/reglas.md`), que tienen el mismo contenido y se actualizan con cada versión. Comprueba antes que ese fichero existe. Enséñale además las notas propias de su `CLAUDE.md` que no sean reglas del equipo, para conservarlas al final de la plantilla. Pregúntale si quiere sustituirlo (guardando el antiguo como `CLAUDE.v12.md`). Lo mismo con una carpeta `.claude\skills\datasphere-tenant\` antigua: avisa de que duplica la skill del plugin y propón retirarla (solo con su OK).
3. **Copia** al workspace, sin sobrescribir ficheros existentes:
   - `<PLANTILLA>/CLAUDE.md`, `<PLANTILLA>/README.md` y `<PLANTILLA>/comprobar_entorno.cmd`
   - la carpeta `<PLANTILLA>/_plantilla`
   - el tenant del equipo: `<TENANTS>/inetum-bdc/tenant.cmd` y `<TENANTS>/inetum-bdc/scripts/` a `inetum-bdc\` (no copies `conocimiento.md`: se lee siempre desde el plugin). Crea `inetum-bdc\docs\aprendizajes.md` con una cabecera si no existe.
4. **Comprueba el entorno** sin instalar nada: `node -v` (debe ser 20–24) y `datasphere --version`. Si falta algo, indica cómo instalarlo (`npm install -g @sap/datasphere-cli`) y deja que lo haga el usuario.
5. **Login:** si `datasphere spaces list --host <DSP_HOST de inetum-bdc>` falla por autenticación, pide al usuario que cree su OAuth Client *Interactive Usage* (Redirect URI `http://localhost:8080`) y ejecute `inetum-bdc\scripts\login.cmd`. No lo ejecutes tú: requiere navegador y SSO.
6. **Datos (opcional):** si quiere consultar datos desde Claude, recomiéndale instalar el plugin `sap-bdc-datos` y ejecutar `/sap-bdc-datos:configurar` (inetum-bdc) y, para tenants de cliente, `/sap-bdc-datos:conectar`. Si el workspace tiene una carpeta `herramientas\` de versiones anteriores, avisa de que ya no hace falta (esas herramientas van ahora en `sap-bdc-datos`).

Resume al final qué se ha creado y qué queda pendiente.
