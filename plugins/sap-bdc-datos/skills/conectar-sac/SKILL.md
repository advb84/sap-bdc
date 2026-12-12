---
name: conectar-sac
description: Guía la conexión opcional de un tenant SAP Analytics Cloud por MCP en modo de solo lectura.
disable-model-invocation: true
---

Pide solo el alias si falta. Indica al usuario que ejecute `conectar_sac.ps1` desde la carpeta `plugins/sap-bdc-datos/herramientas` del plugin instalado. Debe usar el origen HTTPS de SAC y la URL de token del cliente OAuth con permiso Story Listing. El script pide Client ID y Client Secret en el terminal y los guarda en Windows. Mantén las credenciales fuera del chat. No ejecutes el configurador en nombre del usuario.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\conectar_sac.ps1 -Alias cliente-demo -SacHost 'https://TENANT.sapanalytics.cloud' -TokenUrl 'URL_HTTPS_DEL_TOKEN'
```

En una nueva sesión, comprueba `/mcp` y pide una búsqueda breve en el alias elegido. Reutiliza el catálogo y pide refrescar solo si hace falta. Los IDs de modelo SAC visibles no acreditan el consumo de un objeto de Datasphere.

Para habilitar copias, el usuario ejecuta el configurador con `-HabilitarCopia` y usa un cliente OAuth con Story Listing y Story Handling. Solicita origen y carpeta. La escritura requiere pulsar Sí en la ventana local de Windows que muestra el conector para esa copia.
