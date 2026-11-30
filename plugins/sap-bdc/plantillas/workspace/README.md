# Workspace SAP Datasphere — equipo SAP BDC de Inetum

Carpeta de trabajo para modelar en SAP Datasphere con Claude Code y el plugin **`sap-bdc`**.

| Ruta | Para qué |
|---|---|
| `CLAUDE.md` | Reglas mínimas que Claude Code lee al abrir esta carpeta |
| `comprobar_entorno.cmd <alias>` | Comprueba Node.js, CLI y sesión contra un tenant |
| `_plantilla\` | Se copia como `<alias>` para dar de alta otros tenants |
| `inetum-bdc\` | Tenant SAP BDC del equipo, ya configurado (solo URLs) |

## Uso rápido
1. `inetum-bdc\scripts\login.cmd` (pide tu OAuth Client *Interactive Usage*).
2. `comprobar_entorno.cmd inetum-bdc`
3. Pide lo que necesites indicando tenant y espacio: *«En inetum-bdc, espacio POC_CLIENTES, haz el inventario»*.

Para otro tenant: *«Da de alta el tenant `<alias>`»*; para consultar sus datos: `/sap-bdc-datos:conectar`. Para revisar un desarrollo antes de desplegarlo: `/sap-bdc:revisor`. Para documentar un modelo (Word Inetum con diagramas editables y evaluación de buenas prácticas SAP): `/sap-bdc:documentador`. Para saber a qué vistas o queries apuntan unos libros AFO: `/sap-bdc:fuentes-afo`. Para vigilar sus cargas cada mañana: `/sap-bdc:vigilante` (deja los informes en `<alias>\vigilante\informes\`). Los ejemplos CSN, la nomenclatura y las reglas viven en el plugin y se actualizan con él.
