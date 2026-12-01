# Formatos Word para documentación de modelos

Por defecto el generador utiliza `plantilla_sap_bdc.docx`. Puedes guardar un Word de cliente como `docs/plantilla_word.docx` dentro de la carpeta de su tenant. El documentador ofrece ese formato al elegir el tenant y también admite un archivo distinto para una sola entrega.

## Preparar el Word del cliente

- Entrega al documentador el Word `.docx` tal como lo tienes. Usa una plantilla en blanco del cliente si hay texto de otro proyecto que no deba copiarse.
- Se conserva el documento original en la copia de salida y se añade el informe al final con sus estilos de Word. Si ya hay un marcador `{{CONTENIDO_SAP_BDC}}` en un párrafo independiente, se inserta en ese punto.
- Puedes usar `{{TITULO}}`, `{{SUBTITULO}}` y `{{VERSION}}` en párrafos independientes de la portada. Las secciones usan los estilos de título y texto de Word. Para personalizar las tablas del informe, puedes crear un estilo de tabla llamado `SAP BDC Tabla`.
- El generador escribe otro archivo y conserva la plantilla original. Guarda los formatos de clientes en su workspace local.

```text
python generar_documento.py spec.json salida.docx --workspace "C:\Claude\tenants"
python generar_documento.py spec.json salida.docx --plantilla "C:\Modelos\Plantilla Cliente.docx"
python generar_documento.py spec.json salida.docx --estandar
```

Con `--workspace` el alias se toma de `tenant` en el spec. Si el tenant no tiene plantilla, puedes elegir `--estandar`. Una plantilla elegida que no se puede abrir da un error.

## Ficheros
| Fichero | Para qué |
|---|---|
| `sap_bdc_docx.py` | Clase `DocSapBdc`. Métodos: portada (título, subtítulo, dos líneas), `h1`, `h2`, `p` (con `**negrita**`), `lista`, `code`, `tabla(cabecera, filas, anchos)`, `nota(título, líneas…)`, `imagen(ruta, ancho_cm, pie)`, `diagrama(columnas, aristas, titulos, leyenda, pie=…)`, `salto`, `guardar`. También cambia la referencia del pie (`ref_pie`). |
| `diagrama_word.py` | Diagramas de flujo por capas **editables en Word** (formas y conectores nativos pegados a las cajas). Úsalo en lugar de imágenes PNG. |
| `generar_documento.py` | Documento técnico-funcional completo de un modelo a partir de un spec JSON (lo usa `/sap-bdc:documentador`). |
| `exportar_pdf.ps1` | Con Word: actualiza el índice y los campos. Usa `-SoloWord` para dejar únicamente el .docx. Exporta a PDF si se solicita. |

## Pasos
1. Copia `sap_bdc_docx.py` a la carpeta del documento (o añade esta carpeta a `sys.path`) y escribe un `gen_doc.py` con el contenido.
2. `python gen_doc.py`. Necesita `python-docx` (`pip install --user python-docx`).
3. Actualiza el índice con `powershell -ExecutionPolicy Bypass -File exportar_pdf.ps1 <documento.docx> -SoloWord`. Quita `-SoloWord` cuando se haya pedido también PDF.
4. Si se pidió PDF, renderiza **solo 2 o 3 páginas** a baja resolución (por ejemplo, con PyMuPDF a 60–70 dpi): la portada, una página con tabla y otra con figura. No hace falta revisar el documento entero.

## Paginación del informe

El cuerpo generado fluye entre páginas. Los títulos permanecen junto a su primer bloque, y las tablas ajustan su altura y repiten la cabecera. Los saltos del contenido fijo de la portada, índice y contraportada se conservan; los saltos de los párrafos de ejemplo no se duplican en el informe. Para revisar el diseño de un Word existente, vuelve a generarlo desde su spec con la misma plantilla.

## Diagramas
Usa siempre `doc.diagrama(...)`: salen como formas de Word que la persona puede mover y editar. No dibujes diagramas con Pillow salvo que se pida una imagen.

## Herramientas en los PCs del equipo
- Normalmente no hay LibreOffice, pdftoppm ni Graphviz.
- El PDF se hace con Word (COM); las páginas se ven con PyMuPDF (`pip install --user pymupdf`).
- Los diagramas se dibujan con Pillow.
