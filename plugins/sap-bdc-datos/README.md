# SAP Datasphere — Datos

1. Instala el plugin opcional con el instalador.
2. Ejecuta `/sap-bdc-datos:configurar` para preparar Python y el servidor MCP.
3. Ejecuta `/sap-bdc-datos:conectar <alias>` para conectar un tenant del workspace. Introduce las credenciales del OAuth Client Technical User en la terminal cuando el script las solicite. Se guardan en el Administrador de credenciales de Windows.
4. Abre otra sesión y verifica que el servidor activo corresponde a `DSP_HOST` antes de consultar datos.
