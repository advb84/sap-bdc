# SAP Analytics Cloud en Claude Code

El complemento de datos incluye una conexión opcional para buscar historias SAC y los IDs de modelo visibles. Configura cada tenant con su propio alias. El catálogo se reutiliza en memoria durante cinco minutos. Claude recibe páginas de hasta 30 historias.

## Configuración en Windows

1. Instala el ZIP candidato y elige el complemento de datos.
2. En SAC, usa un cliente OAuth con permiso **Story Listing**. Ten a mano el origen HTTPS de SAC, la URL de token, el Client ID y el Client Secret.
3. En PowerShell, abre la carpeta `plugins\sap-bdc-datos\herramientas` de la instalación del marketplace y ejecuta:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\conectar_sac.ps1 -Alias cliente-demo -SacHost 'https://TENANT.sapanalytics.cloud' -TokenUrl 'URL_HTTPS_DEL_TOKEN'
```

El configurador instala el SDK MCP en un entorno separado, guarda las credenciales en Windows y registra `sap-sac-cliente-demo` en Claude Code. Introduce los secretos en el terminal cuando los pida. Para renovar las credenciales del mismo alias y las mismas URLs, repite el comando con `-SoloCredenciales`.

4. Abre otra sesión y comprueba `/mcp`. Pide «En sap-sac-cliente-demo, busca hasta 10 historias de presupuesto y muestra los IDs de modelo visibles». Pide refrescar solo si necesitas consultar de nuevo SAC.

Puedes consultar estas instrucciones desde `/sap-bdc-datos:conectar-sac`. El piloto registra el cruce con Datasphere como «sin comprobar». Para confirmarlo hace falta una asociación verificada al host, espacio y objeto de origen.

- [API REST de SAP Analytics Cloud](https://help.sap.com/docs/SAP_ANALYTICS_CLOUD/14cac91febef464dbb1efce20e3f1613/3ccfab3348dd407db089accb66cff9a2.html)
- [Conexión MCP de Claude Code](https://code.claude.com/docs/en/mcp)

SAC devuelve los IDs de los modelos que puede mostrar. El campo `conexion_remota_visible` indica si SAC aporta metadatos de conexión. Para confirmar un consumidor de Datasphere, verifica el espacio y el objeto de origen.

## Copiar una historia con aprobación

Configura un cliente OAuth autorizado con **Story Listing** y **Story Handling**. Desde la carpeta de herramientas del marketplace instalado, ejecuta el mismo configurador anterior con `-HabilitarCopia`. Se registra un servidor separado, `sap-sac-<alias>-copia`, con su propia credencial guardada en Windows.

En una sesión nueva pide: «Usa sap-sac-cliente-demo-copia para copiar la historia con ID <id> a la carpeta <nombre de carpeta>. Muéstrame el destino y espera mi autorización». El conector comprueba que la historia sea visible y abre una ventana local de Windows. Revisa el host, el ID y la carpeta, y pulsa **Sí** para autorizar una sola copia. La opción predeterminada es **No**. SAC asigna el nombre de la copia.

La operación está preparada para el dominio SAC con CSRF. Si SAC devuelve el ID nuevo, el conector intenta verificarlo en el listado. Ante una respuesta incierta, comprueba el inventario antes de solicitar otra copia. Cambiar el modelo o los gráficos requiere una operación aparte.

- [Copia de historias mediante REST, SAP Community](https://community.sap.com/t5/technology-blog-posts-by-sap/sap-analytics-cloud-apis-getting-started-guide/bc-p/13385813/highlight/true)
- [Permisos OAuth en SAC](https://help.sap.com/docs/SAP_ANALYTICS_CLOUD/00f68c2e08b941f081002fd3691d86a7/4f43b54398fc4acaa5efa32badfe3df6.html?locale=en_GB)
