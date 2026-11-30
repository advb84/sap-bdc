# Documentos con formato Inetum

Cuando alguien pida un documento «formato Inetum» (documentación de un modelo, manual o entrega), **no analices la plantilla**: usa esta librería. La plantilla ya está analizada.

## Plantilla
- Es la guía del equipo, `C:\Claude\plugins\inetum-sap-bdc\guia\Guia_Puesta_en_Marcha_Claude_Code_Datasphere_v*.docx`, que instala `instalar.cmd`.
- Conserva la portada, el índice, las cabeceras, los pies, los estilos y las fuentes Poppins incrustadas.
- La librería la encuentra sola; si no la encuentra, pásale `plantilla=<ruta>`.

## Ficheros
| Fichero | Para qué |
|---|---|
| `inetum_docx.py` | Clase `DocInetum`. Métodos: portada (título, subtítulo, dos líneas), `h1`, `h2`, `p` (con `**negrita**`), `lista`, `code`, `tabla(cabecera, filas, anchos)`, `nota(título, líneas…)`, `imagen(ruta, ancho_cm, pie)`, `diagrama(columnas, aristas, titulos, leyenda, pie=…)`, `salto`, `guardar`. También cambia la referencia del pie (`ref_pie`). |
| `diagrama_word.py` | Diagramas de flujo por capas **editables en Word** (formas y conectores nativos pegados a las cajas). Úsalo en lugar de imágenes PNG. |
| `generar_documento.py` | Documento técnico-funcional completo de un modelo a partir de un spec JSON (lo usa `/sap-bdc:documentador`). |
| `exportar_pdf.ps1` | Con Word: actualiza el índice y los campos, guarda y exporta a PDF junto al .docx. |

## Pasos
1. Copia `inetum_docx.py` a la carpeta del documento (o añade esta carpeta a `sys.path`) y escribe un `gen_doc.py` con el contenido.
2. `python gen_doc.py`. Necesita `python-docx` (`pip install --user python-docx`).
3. `powershell -ExecutionPolicy Bypass -File exportar_pdf.ps1 <documento.docx>`.
4. Revisión: renderiza **solo 2 o 3 páginas** a baja resolución (por ejemplo, con PyMuPDF a 60–70 dpi): la portada, una página con tabla y otra con figura. No hace falta revisar el documento entero.

## Diagramas
Usa siempre `doc.diagrama(...)`: salen como formas de Word que la persona puede mover y editar. No dibujes diagramas con Pillow salvo que se pida una imagen.

## Aspecto de la plantilla (por si hay que dibujar figuras a juego)
- Azul marino `#232D4B` (títulos 1, cabecera de las tablas, cuadrados de la cabecera).
- Amarillo lima `#E6F02A` aprox. (texto de la cabecera de las tablas, banda lateral, portada).
- Magenta `#E6007E` aprox. (títulos 2, «Índice», títulos de las notas).
- Grises `#D5D8E0`, `#EEF0F4` y `#F3F4F7` (bordes y fondos).
- Fuentes: Poppins (incrustada). En las figuras, si Poppins no está instalada, usa Segoe UI o Arial.

## Herramientas en los PCs del equipo
- Normalmente no hay LibreOffice, pdftoppm ni Graphviz.
- El PDF se hace con Word (COM); las páginas se ven con PyMuPDF (`pip install --user pymupdf`).
- Los diagramas se dibujan con Pillow.
