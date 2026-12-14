# SAP Datasphere — Datos

1. Instala el plugin opcional con el instalador.
2. Ejecuta `/sap-bdc-datos:configurar` para preparar Python y el servidor MCP.
3. Ejecuta `/sap-bdc-datos:conectar <alias>` para conectar un tenant del workspace. Introduce las credenciales del OAuth Client Technical User en la terminal cuando el script las solicite. Se guardan en el Administrador de credenciales de Windows.
4. Abre otra sesión y verifica que el servidor activo corresponde a `DSP_HOST` antes de consultar datos.

## Perfil MCP de auditoría

Pon `set DSP_MCP_PROFILE=auditoria` en el `tenant.cmd` del alias y abre una sesión nueva de Claude Code después de instalar el parche con `/sap-bdc-datos:configurar`. Mantiene la conexión, catálogos, definiciones e historial de cargas. Las llamadas fuera de la lista permitida, incluida la ejecución de cadenas, se rechazan antes de llegar a SAP. La configuración es por alias y limita solo su servidor MCP. El CLI y los permisos efectivos del tenant siguen su propia configuración. Quita la línea o usa `lean` para volver al perfil normal.
