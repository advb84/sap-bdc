import csv
import json
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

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
            preparar("sur", "BASE", [{"technicalName": "V", "deployed": True}], {"V": base})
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
            self.assertIn("desplegado_sin_consumidores_detectados", sur["V"]["hallazgos"])
            self.assertNotIn("desplegado_sin_consumidores_detectados", norte["V"]["hallazgos"])
            informe = (raiz / "resultado-sur/resumen.md").read_text(encoding="utf-8")
            self.assertIn("Desplegados sin consumidores detectados (1)", informe)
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

    def test_plan_reutiliza_local_y_ejecuta_solo_read_con_host_confirmado(self):
        spec = importlib.util.spec_from_file_location("limpieza", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", [str(SCRIPT.parent), *sys.path]):
            spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta).resolve()
            tenant = raiz / "cliente"
            ruta = tenant / "espacios" / "BASE"
            (ruta / "inventario").mkdir(parents=True)
            (ruta / "csn").mkdir()
            cfg = tenant / "tenant.cmd"
            cfg.write_text("set DSP_HOST=https://cliente.invalid", encoding="utf-8")
            (ruta / "inventario/views.json").write_text(json.dumps(
                [{"technicalName": n} for n in ("A", "B")]), encoding="utf-8")
            (ruta / "csn/A.json").write_text('{"definitions":{"A":{}}}', encoding="utf-8")
            resumen, filas = mod.generar(raiz, "cliente", "BASE", pendientes=[
                ("BASE", "views", "A"), ("BASE", "views", "B")])
            salida = raiz / "informe"
            mod.guardar(salida, resumen, filas)
            plan = salida / "plan-lectura.json"
            self.assertEqual(resumen["lecturas_faltantes"], [["BASE", "views", "B"]])
            with patch.object(mod, "comando_cli", return_value=["cli"]), patch.object(mod.subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "confirmación"):
                    mod.ejecutar_plan(plan, "huella incorrecta")
                run.assert_not_called()
                cfg.write_text("set DSP_HOST=https://otro.invalid", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Cambió el host"):
                    mod.ejecutar_plan(plan, resumen["huella_plan"])
                run.assert_not_called()
                cfg.write_text("set DSP_HOST=https://cliente.invalid", encoding="utf-8")
                run.return_value = subprocess.CompletedProcess([], 0, '{"definitions":{"B":{}}}', "")
                resultado = mod.ejecutar_plan(plan, resumen["huella_plan"])
                self.assertEqual(resultado["guardados"], [["BASE", "views", "B"]])
                self.assertEqual(run.call_args.args[0], ["cli", "objects", "views", "read",
                    "--space", "BASE", "--technical-name", "B", "--host", "https://cliente.invalid"])
                self.assertTrue((ruta / "csn/B.json").is_file())
                segundo = mod.ejecutar_plan(plan, resumen["huella_plan"])
                self.assertEqual(segundo["reutilizados"], [("BASE", "views", "B")])
                self.assertEqual(run.call_count, 1)
