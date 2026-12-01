import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CSN = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/csn"


class GenerarTaskChainTest(unittest.TestCase):
    def generar(self, directorio, *opciones):
        return subprocess.run(
            [sys.executable, "-B", str(CSN / "generar_task_chain.py"),
             "--nombre", "TC_FI_SALDOS", "--etiqueta", "Actualizar saldos",
             "--vista", "3VR_FI_SALDOS", "--directorio", str(directorio), *opciones],
            capture_output=True, text=True, check=False,
        )

    def test_persistencia_y_proteccion_del_fichero(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "TC_FI_SALDOS.json"
            res = self.generar(carpeta)
            self.assertEqual(res.returncode, 0, res.stderr)
            csn = json.loads(ruta.read_text(encoding="utf-8"))["taskchains"]["TC_FI_SALDOS"]
            self.assertEqual(csn["nodes"][1]["taskIdentifier"]["activity"], "PERSIST")
            self.assertEqual(csn["links"][0]["startNode"]["statusRequired"], "ANY")
            antes = ruta.read_bytes()
            self.assertNotEqual(self.generar(carpeta).returncode, 0)
            self.assertEqual(ruta.read_bytes(), antes)

    def test_flujos_en_paralelo_esperan_exito(self):
        with tempfile.TemporaryDirectory() as carpeta:
            res = self.generar(carpeta, "--flujo", "2RF_FI_A", "--flujo", "2RF_FI_B")
            self.assertEqual(res.returncode, 0, res.stderr)
            ruta = Path(carpeta) / "TC_FI_SALDOS.json"
            cadena = json.loads(ruta.read_text(encoding="utf-8"))["taskchains"]["TC_FI_SALDOS"]
            self.assertEqual([n["type"] for n in cadena["nodes"]],
                             ["START", "TASK", "TASK", "AND", "TASK"])
            self.assertEqual([enlace["startNode"]["statusRequired"] for enlace in cadena["links"]],
                             ["ANY", "ANY", "COMPLETED", "COMPLETED", "ANY"])
            self.assertTrue(all(not n["ignoreError"] for n in cadena["nodes"] if n["type"] == "TASK"))

    def test_snapshot_requiere_un_paso_de_referencia(self):
        with tempfile.TemporaryDirectory() as carpeta:
            self.assertNotEqual(self.generar(carpeta, "--tabla-snapshot", "1RT_ECC_A").returncode, 0)
            ejemplo = CSN / "ejemplo_task_chain.json"
            opciones = ("--tabla-snapshot", "1RT_ECC_A", "--nodo-snapshot", "1")
            res = self.generar(carpeta, *opciones, "--referencia-snapshot", str(ejemplo))
            self.assertNotEqual(res.returncode, 0)

            # Valores sintéticos para probar la copia, sin declarar códigos de SAP.
            referencia = json.loads(ejemplo.read_text(encoding="utf-8"))
            paso = next(iter(referencia["taskchains"].values()))["nodes"][1]["taskIdentifier"]
            paso.update(applicationId="APP_PRUEBA", activity="ACTIVIDAD_PRUEBA")
            ruta = Path(carpeta) / "referencia.json"
            ruta.write_text(json.dumps(referencia), encoding="utf-8")
            res = self.generar(carpeta, *opciones, "--referencia-snapshot", str(ruta))
            self.assertEqual(res.returncode, 0, res.stderr)
            destino = Path(carpeta) / "TC_FI_SALDOS.json"
            cadena = json.loads(destino.read_text(encoding="utf-8"))["taskchains"]["TC_FI_SALDOS"]
            self.assertEqual(cadena["nodes"][1]["taskIdentifier"], dict(paso, objectId="1RT_ECC_A"))
            self.assertEqual(cadena["links"][1]["startNode"]["statusRequired"], "COMPLETED")
