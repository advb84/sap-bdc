import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REF = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias"
SCRIPT = REF / "documentos/resumir_linaje.py"


class ResumirLinajeTest(unittest.TestCase):
    def resumen(self, carpeta, *opciones):
        res = subprocess.run([sys.executable, "-B", str(SCRIPT), str(carpeta), *opciones],
                             capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    def test_linaje_del_modelo_preserva_referencia_sin_exportacion(self):
        with tempfile.TemporaryDirectory() as carpeta:
            destino = Path(carpeta)
            for ejemplo in ("ejemplo_vista_fact", "ejemplo_modelo_analitico", "ejemplo_task_chain"):
                archivo = REF / "csn" / f"{ejemplo}.json"
                (destino / archivo.name).write_bytes(archivo.read_bytes())
            modelo = "5AM_FI_REAL_VS_PLAN"
            datos = self.resumen(destino, "--raiz", modelo)
            ids = {f["nombre"]: f["id"] for f in datos["objetos"]}
            self.assertEqual(set(ids), {"4VF_FI_REAL_VS_PLAN", modelo})
            self.assertIn({"destino": ids[modelo], "clase": "origen",
                           "origen": ids["4VF_FI_REAL_VS_PLAN"]}, datos["enlaces"])
            self.assertIn({"destino": ids["4VF_FI_REAL_VS_PLAN"], "clase": "origen",
                           "referencia": "3VF_CO_COSTES_REAL_PLAN", "estado": "ausente_o_ambigua"},
                          datos["enlaces"])

    def test_join_fuentes_calificadas_y_consumidores_desde_la_raiz(self):
        with tempfile.TemporaryDirectory() as carpeta:
            p = Path(carpeta)
            objetos = {
                "A": {"kind": "entity"},
                "B": {"kind": "entity"},
                "V": {"query": {"SELECT": {"from": {"join": "left", "args": [
                    {"ref": ["A"], "as": "a"}, {"ref": ["FUERA.B"], "as": "b"}]},
                    "columns": [{"ref": ["a", "COLUMNA"]}]}}},
                "U": {"query": {"SELECT": {"from": {"ref": ["V"]}}}},
                "OTRA": {"query": {"SELECT": {"from": {"ref": ["B"]}}}},
            }
            for nombre, objeto in objetos.items():
                (p / f"{nombre}.json").write_text(json.dumps({"definitions": {nombre: objeto}}),
                                                encoding="utf-8")
            (p / "_tipos.json").write_text(json.dumps({
                "A": ["LOCAL", "local-tables"], "B": ["FUERA", "remote-tables"],
                "V": ["LOCAL", "views"], "U": ["LOCAL", "views"], "OTRA": ["LOCAL", "views"],
            }), encoding="utf-8")
            datos = self.resumen(p, "--raiz", "LOCAL.V", "--consumidores")
            self.assertEqual({o["nombre"] for o in datos["objetos"]}, {"A", "B", "V", "U"})
            self.assertEqual(len(datos["enlaces"]), 3)
            self.assertTrue(all("origen" in enlace for enlace in datos["enlaces"]))
            self.assertNotIn("COLUMNA", json.dumps(datos))
            otra = self.resumen(p, "--raiz", "OTRA")
            self.assertEqual(len(otra["objetos"]), 1)
            self.assertEqual(otra["enlaces"][0]["estado"], "ausente_o_ambigua")

    def test_no_asigna_una_referencia_ambigua(self):
        with tempfile.TemporaryDirectory() as carpeta:
            p = Path(carpeta)
            for archivo in ("origen-a.json", "origen-b.json"):
                (p / archivo).write_text('{"definitions":{"ORIGEN":{}}}', encoding="utf-8")
            (p / "vista.json").write_text(
                '{"definitions":{"V":{"query":{"SELECT":{"from":{"ref":["ORIGEN"]}}}}}}',
                encoding="utf-8",
            )
            datos = self.resumen(p, "--raiz", "V")
            self.assertEqual(len(datos["objetos"]), 1)
            self.assertEqual(datos["enlaces"][0]["referencia"], "ORIGEN")
            self.assertEqual(datos["enlaces"][0]["estado"], "ausente_o_ambigua")

    def test_detalle_acotado_solo_para_el_alcance_sin_literales(self):
        with tempfile.TemporaryDirectory() as carpeta:
            p = Path(carpeta)
            csn = {"definitions": {
                "OTRA": {"params": {"FUERA_DE_ALCANCE": {}}},
                "V": {
                    "elements": {**{f"K{i}": {"key": True} for i in range(10)},
                                 "IMPORTE": {"@Aggregation.default": {"#": "SUM"}}},
                    "params": {"P_ANIO": {}},
                    "@DataWarehouse.consumption.external": False,
                    "query": {"SELECT": {"from": {"join": "left", "args": [
                        {"ref": ["A"]}, {"ref": ["B"]}]},
                        "where": [{"ref": ["K0"]}, "=", {"val": "LITERAL_NO_INCLUIDO"}]}},
                },
            }}
            (p / "v.json").write_text(json.dumps(csn), encoding="utf-8")
            datos = self.resumen(p, "--raiz", "V", "--detalle")
            evidencia = datos["objetos"][0]["evidencia"]
            self.assertEqual(evidencia["claves"]["total"], 10)
            self.assertEqual(len(evidencia["claves"]["muestra"]), 8)
            self.assertEqual(evidencia["medidas"]["muestra"], ["IMPORTE"])
            self.assertEqual(evidencia["parametros"]["muestra"], ["P_ANIO"])
            self.assertFalse(evidencia["exposicion_declarada"])
            self.assertEqual(evidencia["consulta"], {"joins": {"left": 1}, "bloques_con_filtros": 1})
            for texto in ("FUERA_DE_ALCANCE", "LITERAL_NO_INCLUIDO"):
                self.assertNotIn(texto, json.dumps(datos))
            self.assertNotIn("evidencia", self.resumen(p, "--raiz", "V")["objetos"][0])
