import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/resumir_inventario.py"


class ResumirInventarioTest(unittest.TestCase):
    def test_inventario_agrupado_y_antecedentes_acotados_al_espacio(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            espacio = raiz / "cliente-a" / "CONTROL"
            inventario = espacio / "inventario"
            inventario.mkdir(parents=True)
            nombre = "3VR_FI_SALDOS"
            (inventario / "views.json").write_text(json.dumps([
                {"technicalName": nombre, "businessName": "Saldos"},
                {"technicalName": nombre},
                {"technicalName": nombre + "_ANT"},
                {"incompleto": True},
            ]), encoding="utf-8-sig")
            (inventario / "local-tables.json").write_text("[]", encoding="utf-8")
            (inventario / "analytic-models.json").write_text("{", encoding="utf-8")
            (inventario / "mcp_space_assets.json").write_text('{"value":[]}', encoding="utf-8")
            for base, proyecto, texto in [
                (espacio, "saldos", f"{nombre} alimenta 5AM_FI_SALDOS."),
                (espacio, "historico", f"{nombre}_ANT"),
                (raiz / "cliente-b" / "CONTROL", "otro", nombre),
            ]:
                destino = base / proyecto
                destino.mkdir(parents=True)
                (destino / "README.md").write_text(texto, encoding="utf-8")
            res = subprocess.run([sys.executable, "-B", str(SCRIPT), str(espacio), "--objeto", nombre],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)
            datos = json.loads(res.stdout)
            self.assertEqual(datos["tipos"]["views"], {
                "objetos_distintos": 2, "ejemplos": [nombre, nombre + "_ANT"],
                "coincidencia": {"technicalName": nombre, "businessName": "Saldos"},
                "registros_sin_nombre": 1, "registros_duplicados": 1,
            })
            self.assertEqual(datos["tipos"]["local-tables"]["objetos_distintos"], 0)
            self.assertIn("analytic-models", datos["errores"])
            self.assertIn("remote-tables", datos["sin_exportacion"])
            self.assertNotIn("mcp_space_assets", res.stdout)
            self.assertEqual(datos["antecedentes"]["coincidencias"], 1)
            self.assertEqual(datos["antecedentes"]["extractos"][0]["archivo"], "saldos/README.md")
