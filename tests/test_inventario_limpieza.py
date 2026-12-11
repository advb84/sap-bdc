import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/inventario_limpieza.py"


class LimpiezaTest(unittest.TestCase):
    def test_comando_aisla_tenants_y_reconoce_consumo_entre_espacios(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            def preparar(tenant, espacio, objetos, csns):
                ruta = raiz / tenant / "espacios" / espacio
                (ruta / "inventario").mkdir(parents=True)
                (ruta / "csn").mkdir()
                (raiz / tenant / "tenant.cmd").touch()
                (ruta / "inventario/views.json").write_text(json.dumps(objetos), encoding="utf-8")
                for nombre, doc in csns.items():
                    (ruta / "csn" / f"{nombre}.json").write_text(json.dumps(doc), encoding="utf-8")

            base = {"definitions": {"V": {"kind": "entity"}}}
            borrador = {"definitions": {"D": {"kind": "entity"}}, "editorSettings": {"D": {"uiModel": "{"}}}
            consumer = {"definitions": {"C": {"query": {"SELECT": {"from": {"ref": ["BASE.V"]}}}}}}
            preparar("norte", "BASE", [{"technicalName": "V"}, {"technicalName": "D", "deployed": False}],
                     {"V": base, "D": borrador})
            preparar("sur", "BASE", [{"technicalName": "V"}], {"V": base})
            preparar("norte", "CONSUMO", [{"technicalName": "C"}], {"C": consumer})

            def auditar(tenant, *args):
                out = raiz / f"resultado-{tenant}"
                proc = subprocess.run([sys.executable, "-B", str(SCRIPT), str(raiz), tenant, "BASE",
                                       *args, "--salida", str(out)], capture_output=True, check=True)
                summary = json.loads(proc.stdout)
                self.assertEqual(summary["tenant"], tenant)
                with (out / "inventario.csv").open(encoding="utf-8-sig", newline="") as stream:
                    self.assertEqual(len(list(csv.DictReader(stream))), summary["total_objetos"])
                return {f["objeto"]: f for f in json.loads((out / "inventario.json").read_text(encoding="utf-8"))}

            norte = auditar("norte", "--consumidores", "CONSUMO")
            self.assertEqual(norte["V"]["consumidores"], [["CONSUMO", "views", "C", "origen"]])
            self.assertIn("sin_desplegar", norte["D"]["hallazgos"])
            self.assertIn("error_estructural", norte["D"]["hallazgos"])
            sur = auditar("sur")
            self.assertEqual(sur["V"]["consumidores"], [])
            self.assertIn("sin_consumidores_detectados", sur["V"]["hallazgos"])
            with self.assertRaises(subprocess.CalledProcessError):
                auditar("sur", "--csn", "BASE", str(raiz / "norte/espacios/BASE/csn"))

    def test_descubre_exportaciones_locales_y_declara_versiones_conflictivas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            tenant = raiz / "cliente"
            espacio = tenant / "espacios" / "BASE"
            (espacio / "inventario").mkdir(parents=True)
            (tenant / "tenant.cmd").touch()
            (espacio / "inventario/views.json").write_text(json.dumps(
                [{"technicalName": n} for n in ("A", "B", "C")]), encoding="utf-8")
            for carpeta, nombre, definicion in (
                ("desarrollo/tmp", "A_desplegada", {"query": {"SELECT": {"from": {"ref": ["B"]}}}}),
                ("desarrollo/ref", "B_leida", {"kind": "entity"}),
                ("otro/ref", "B_leido", {"kind": "entity", "changed": True}),
                ("desarrollo", "C", {"kind": "entity"}),
            ):
                p = espacio / carpeta
                p.mkdir(parents=True, exist_ok=True)
                (p / f"{nombre}.json").write_text(json.dumps(
                    {"definitions": {nombre.split("_")[0]: definicion}}), encoding="utf-8")
            out = raiz / "resultado"
            proc = subprocess.run([sys.executable, "-B", str(SCRIPT), str(raiz), "cliente", "BASE",
                                   "--salida", str(out)], capture_output=True, check=True)
            self.assertEqual(json.loads(proc.stdout)["cobertura"][0]["csn_revisados"], 1)
            filas = {f["objeto"]: f for f in json.loads((out / "inventario.json").read_text(encoding="utf-8"))}
            self.assertEqual(filas["A"]["csn"], "desarrollo/tmp/A_desplegada.json")
            self.assertEqual(filas["B"]["consumidores"], [["BASE", "views", "A", "origen"]])
            self.assertFalse(filas["B"]["csn"])
            self.assertFalse(filas["C"]["csn"])
