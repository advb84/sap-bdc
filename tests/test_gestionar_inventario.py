import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


REF = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias"
sys.path.insert(0, str(REF))
import gestionar_inventario as inventario
from resumir_inventario import resumir


class GestionarInventarioTest(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name).resolve()
        self.espacio = self.crear_espacio("norte")

    def crear_espacio(self, tenant):
        espacio = self.raiz / tenant / "espacios" / "CONTROL"
        espacio.mkdir(parents=True)
        (espacio.parent.parent / "tenant.cmd").write_text(
            f'SET "DSP_HOST=https://{tenant}.example.invalid"\n', encoding="utf-8"
        )
        return espacio

    def actualizar(self, registros, fallo=None, espacio=None):
        espacio = espacio or self.espacio
        def pagina(comando, **_):
            tipo = comando[2]
            self.assertEqual(comando[1:4], ["objects", tipo, "list"])
            self.assertEqual(comando[4:8], ["--space", "CONTROL", "--top", "200"])
            self.assertEqual(comando[-2:], ["--host", f"https://{espacio.parent.parent.name}.example.invalid"])
            inicio = int(comando[9])
            if fallo == (tipo, inicio):
                return subprocess.CompletedProcess(comando, 1, "", "")
            datos = registros.get(tipo, [])
            return subprocess.CompletedProcess(comando, 0, json.dumps(datos[inicio:inicio + 200]), "")

        with patch.object(inventario, "comando_cli", return_value=["cli"]), \
                patch.object(inventario.subprocess, "run", side_effect=pagina) as cli:
            salida = inventario.actualizar(espacio)
            return salida, cli.call_args_list

    def test_historial_paginacion_y_cambios_por_espacio(self):
        anterior = [{"technicalName": f"V{i:03}", "businessName": "Original"} for i in range(201)]
        primero, llamadas = self.actualizar({"views": anterior})
        self.assertIn("200", [c.args[0][9] for c in llamadas if c.args[0][2] == "views"])
        self.assertEqual(primero["tenant"], "norte")
        self.assertEqual(primero["tipos"], list(inventario.TIPOS_CLI))
        self.assertEqual(inventario.diferencias(self.espacio)["estado"], "sin_copia_anterior")

        reciente = [*anterior[1:-1], {"technicalName": "V200", "businessName": "Nuevo"},
                    {"technicalName": "V201"}]
        segundo, _ = self.actualizar({"views": reciente})
        self.assertNotEqual(primero["ruta"], segundo["ruta"])
        cambios = inventario.diferencias(self.espacio)["tipos"]["views"]
        self.assertEqual(cambios["altas"], ["V201"])
        self.assertEqual(cambios["bajas"], ["V000"])
        self.assertEqual(cambios["modificados"], [{"technicalName": "V200", "campos": ["businessName"]}])
        self.assertEqual(resumir(self.espacio, "V200")["tipos"]["views"]["coincidencia"]["businessName"], "Nuevo")

        otro = self.crear_espacio("sur")
        self.assertEqual(inventario.diferencias(otro)["copias_completas"], 0)
        self.actualizar({"views": [{"technicalName": "V200", "businessName": "Otro tenant"}]}, espacio=otro)
        self.assertEqual(resumir(otro, "V200")["tipos"]["views"]["coincidencia"]["businessName"], "Otro tenant")
        self.assertEqual(resumir(self.espacio, "V200")["tipos"]["views"]["coincidencia"]["businessName"], "Nuevo")

    def test_actualizacion_incompleta_preserva_la_copia_y_no_infiere_bajas(self):
        vistas = [{"technicalName": f"V{i}"} for i in range(201)]
        primero, _ = self.actualizar({"views": vistas})
        with self.assertRaisesRegex(ValueError, "views, página 2"):
            self.actualizar({"views": vistas}, fallo=("views", 200))
        ruta, datos = inventario.inventario_actual(self.espacio)
        self.assertEqual(str(ruta), primero["ruta"])
        self.assertEqual(datos["exportada_utc"], primero["exportada_utc"])
        self.assertEqual(inventario.diferencias(self.espacio)["copias_completas"], 1)
        self.assertEqual(list((self.espacio / "inventario").glob(".preparacion-*")), [])

    def test_exportacion_anterior_sigue_disponible_sin_fecha(self):
        carpeta = self.espacio / "inventario"
        carpeta.mkdir()
        (carpeta / "views.json").write_text('[{"technicalName":"V"}]', encoding="utf-8")
        ruta, datos = inventario.inventario_actual(self.espacio)
        self.assertEqual(ruta, carpeta)
        self.assertIsNone(datos)
        self.assertEqual(resumir(self.espacio)["tipos"]["views"]["ejemplos"], ["V"])
