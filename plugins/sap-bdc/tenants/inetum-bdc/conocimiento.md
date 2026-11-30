# Conocimiento compartido — tenant inetum-bdc

> Mantenido por el equipo en el plugin `sap-bdc`. Los aprendizajes personales van en `inetum-bdc\docs\aprendizajes.md` de cada workspace; los que sirvan a todos, se proponen para este fichero.

- Tenant SAP BDC de Inetum: `https://inetum-sapbdc-ds.eu10.hcs.cloud.sap` (eu10).
- Formato CSN de vista Fact y modelo analítico validado con `create` (noviembre 2026): ver las referencias CSN del plugin.
- Columnas de contenido SAP enriquecidas desde Databricks: en OData aparecen como `_SAP_1_X`; en CSN/SQL son `/SAP/1_X`.
- Espacios de People Intelligence (`SAP_SF_*_JG`) y espacios gestionados por SAP (`DATABRICKS*`, `SFCPART*`): solo lectura.
- Espacio de pruebas y PoC: `POC_CLIENTES`.
- Task chains (noviembre 2026): solo existía `FILES_SPACE / Task_Chain_TF_delta_I_Supplier` (usada como plantilla). `POC_CLIENTES / TC_FI_REAL_VS_PLAN` persiste `4VF_FI_REAL_VS_PLAN` (2–4 s; la cadena completa, unos 33 s), **sin planificar**: re-ejecutar cuando lleguen datos nuevos al origen.
- Nomenclatura v2 aplicada en POC_CLIENTES (2026-11-06): `ZV_FI_ACTPLN_FACT`, `ZAM_FI_REAL_VS_PLAN` y `ZTC_FI_REAL_VS_PLAN` se sustituyeron por `4VF_FI_REAL_VS_PLAN`, `5AM_FI_REAL_VS_PLAN` y `TC_FI_REAL_VS_PLAN` (las TC van sin dígito) y se borraron. `ZLT_PRUEBA` también se borró.
- Los nombres que empiezan por dígito aparecen en `$metadata` OData con `_` delante (`_5AM_…`). Las consultas MCP funcionan con el nombre técnico.
- `objects <tipo> delete --force` no devuelve salida si el borrado va bien: verificar siempre con `list`. Las ejecuciones por MCP aparecen con el usuario `ODATA_BDC`.
