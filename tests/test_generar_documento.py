import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GENERADOR = (Path(__file__).resolve().parents[1]
             / "plugins/sap-bdc/referencias/documentos/generar_documento.py")


@unittest.skipUnless(importlib.util.find_spec("docx"), "requiere python-docx")
class GenerarDocumentoTest(unittest.TestCase):
    def setUp(self):
        from docx import Document

        self.documento = Document
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        self.spec = self.raiz / "spec.json"
        self.salida = self.raiz / "salida.docx"

    def preparar(self, alias, tiene_plantilla=True):
        tenant = self.raiz / alias
        docs = tenant / "docs"
        docs.mkdir(parents=True)
        (tenant / "tenant.cmd").write_text("", encoding="utf-8")
        self.spec.write_text(json.dumps({
            "tenant": alias, "titulo": "Modelo de prueba", "cifras": ["Un objeto"],
            "diagramas": [{"columnas": [[["a", "Origen", "tabla", ""]]], "aristas": []}],
        }), encoding="utf-8")
        ruta = docs / "plantilla_word.docx"
        if tiene_plantilla:
            doc = self.documento()
            doc.sections[0].header.paragraphs[0].text = f"Cabecera {alias}"
            doc.sections[0].footer.paragraphs[0].text = f"Pie {alias}"
            doc.add_paragraph("{{TITULO}}", "Title")
            doc.add_paragraph("{{CONTENIDO_SAP_BDC}}")
            doc.add_paragraph("Texto fijo de cierre")
            doc.save(ruta)
        return ruta

    def generar(self, *opciones, salida=None):
        return subprocess.run([
            sys.executable, "-B", str(GENERADOR), str(self.spec),
            str(salida or self.salida), *map(str, opciones),
        ], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)

    def test_tenant_y_plantilla_puntual_preservan_el_formato_original(self):
        plantilla_a = self.preparar("cliente-a")
        plantilla_b = self.preparar("cliente-b")
        original_b = plantilla_b.read_bytes()
        for opciones, esperado in ((("--workspace", self.raiz), "cliente-b"),
                                   (("--plantilla", plantilla_a), "cliente-a")):
            with self.subTest(opciones=opciones):
                resultado = self.generar(*opciones)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                doc = self.documento(self.salida)
                self.assertEqual(doc.sections[0].header.paragraphs[0].text, f"Cabecera {esperado}")
                self.assertEqual(doc.sections[0].footer.paragraphs[0].text, f"Pie {esperado}")
                textos = [p.text for p in doc.paragraphs]
                self.assertIn("Modelo de prueba", textos)
                self.assertLess(textos.index("Resumen"), textos.index("Texto fijo de cierre"))
                self.assertIn("wsp", doc.element.xml)
        self.assertEqual(plantilla_b.read_bytes(), original_b)

    def test_word_de_cliente_se_usa_directamente_sin_marcadores(self):
        plantilla = self.preparar("cliente-directo")
        doc = self.documento(plantilla)
        marcador = next(p for p in doc.paragraphs if p.text == "{{CONTENIDO_SAP_BDC}}")
        marcador._p.getparent().remove(marcador._p)
        doc.paragraphs[0].text = "Portada del cliente"
        doc.save(plantilla)
        original = plantilla.read_bytes()
        resultado = self.generar("--plantilla", plantilla)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        salida = self.documento(self.salida)
        textos = [p.text for p in salida.paragraphs]
        self.assertIn("Portada del cliente", textos)
        self.assertLess(textos.index("Texto fijo de cierre"), textos.index("Resumen"))
        self.assertEqual(salida.sections[0].header.paragraphs[0].text, "Cabecera cliente-directo")
        self.assertEqual(plantilla.read_bytes(), original)

    def test_flujo_no_repite_saltos_de_la_plantilla_entre_bloques(self):
        from docx.enum.text import WD_BREAK
        from docx.oxml.ns import qn

        self.preparar("cliente-flujo")
        plantilla = self.documento(GENERADOR.with_name("plantilla_sap_bdc.docx"))
        portada = plantilla.paragraphs[0]
        portada.add_run().add_break(WD_BREAK.PAGE)
        separador = next(p for p in plantilla.paragraphs
                        if p.style.style_id == "Normal" and not p.text.strip())
        separador.add_run().add_break(WD_BREAK.PAGE)
        ruta_cliente = self.raiz / "formato-flujo.docx"
        plantilla.save(ruta_cliente)
        resultado = self.generar("--plantilla", ruta_cliente)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        salida = self.documento(self.salida)
        indice = next(i for i, p in enumerate(salida.paragraphs) if p.text == "Resumen")
        antes, cuerpo = salida.paragraphs[:indice], salida.paragraphs[indice:]
        self.assertTrue(any(list(p._p.iter(qn("w:br"))) for p in antes))
        self.assertFalse(any(b.get(qn("w:type")) == "page" for p in cuerpo
                             for b in p._p.iter(qn("w:br"))))
        for p in cuerpo:
            self.assertFalse(p.paragraph_format.page_break_before)
            if p.style.style_id in {"Ttulo1", "Ttulo2"}:
                self.assertTrue(p.paragraph_format.keep_with_next)

    def test_tablas_no_heredan_alturas_de_ejemplo_de_la_plantilla(self):
        from docx.enum.table import WD_ROW_HEIGHT_RULE
        from docx.oxml.ns import qn
        from docx.shared import Cm

        self.preparar("cliente-tablas")
        plantilla = self.documento(GENERADOR.with_name("plantilla_sap_bdc.docx"))
        for tabla in plantilla.tables:
            for fila in tabla.rows:
                fila.height = Cm(5)
                fila.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
                fila.cells[0].paragraphs[0].paragraph_format.page_break_before = True
        ruta_cliente = self.raiz / "formato-tablas.docx"
        plantilla.save(ruta_cliente)
        resultado = self.generar("--plantilla", ruta_cliente)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        salida = self.documento(self.salida)
        self.assertGreaterEqual(len(salida.tables), 2)
        for tabla in salida.tables:
            for fila in tabla.rows:
                self.assertEqual(fila.height_rule, WD_ROW_HEIGHT_RULE.AUTO)
                self.assertEqual(fila.height, 0)
                for celda in fila.cells:
                    for p in celda.paragraphs:
                        self.assertFalse(p.paragraph_format.page_break_before)
        cabecera = salida.tables[1].rows[0]._tr.trPr
        self.assertIsNotNone(cabecera.find(qn("w:tblHeader")))
        self.assertIsNone(salida.tables[1].rows[1]._tr.trPr.find(qn("w:tblHeader")))

    def test_ausencia_y_errores_no_producen_un_documento_con_otro_formato(self):
        ruta = self.preparar("cliente-sin-plantilla", tiene_plantilla=False)
        self.assertEqual(self.generar("--workspace", self.raiz).returncode, 2)
        self.assertFalse(self.salida.exists())
        ruta.write_bytes(b'archivo no valido')
        self.assertEqual(self.generar("--plantilla", ruta).returncode, 2)
        self.assertFalse(self.salida.exists())
        original = ruta.read_bytes()
        self.assertEqual(self.generar("--plantilla", ruta, salida=ruta).returncode, 2)
        self.assertEqual(ruta.read_bytes(), original)
        resultado = self.generar("--estandar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertTrue(self.salida.is_file())
