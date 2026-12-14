import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CSN = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/csn"


class ValidarCsnTest(unittest.TestCase):
    def ejecutar(self, ruta, *opciones):
        return subprocess.run(
            [sys.executable, "-B", str(CSN / "validar_csn.py"), str(ruta), *opciones],
            capture_output=True, text=True, check=False,
        )

    def test_exportaciones_originales(self):
        for ejemplo in sorted(CSN.glob("ejemplo_*.json")):
            with self.subTest(ejemplo=ejemplo.name), tempfile.TemporaryDirectory() as directorio:
                texto = ejemplo.read_text(encoding="utf-8-sig")
                nombre = next(iter(next(iter(json.loads(texto).values()))))
                ruta = Path(directorio) / f"{nombre}.json"
                ruta.write_text(texto, encoding="utf-8-sig")
                resultado = self.ejecutar(ruta)
                self.assertEqual(resultado.returncode, 0, resultado.stdout)

    def test_diagrama_con_json_invalido_o_enlace_roto(self):
        ejemplo = CSN / "ejemplo_vista_grafica_join.json"
        csn = json.loads(ejemplo.read_text(encoding="utf-8-sig"))
        nombre = next(iter(csn["definitions"]))
        ajustes = csn["editorSettings"][nombre]
        modelo = json.loads(ajustes["uiModel"])
        enlace = next(objeto for objeto in modelo["contents"].values()
                      if objeto.get("classDefinition") == "sap.cdw.querybuilder.ui.AssociationSymbol")
        enlace["targetSymbol"] = "destino-ausente"
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / f"{nombre}.json"
            for ui, esperado in (("{", "JSON"), (json.dumps(modelo), "targetSymbol")):
                with self.subTest(esperado=esperado):
                    ajustes["uiModel"] = ui
                    ruta.write_text(json.dumps(csn), encoding="utf-8")
                    resultado = self.ejecutar(ruta)
                    self.assertEqual(resultado.returncode, 1, resultado.stderr)
                    self.assertIn(esperado, resultado.stdout)

    def test_cadena_con_extremo_ausente(self):
        csn = json.loads((CSN / "ejemplo_task_chain.json").read_text(encoding="utf-8"))
        nombre, objeto = next(iter(csn["taskchains"].items()))
        objeto["links"][0]["endNode"]["nodeId"] = 99
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / f"{nombre}.json"
            ruta.write_text(json.dumps(csn), encoding="utf-8")
            resultado = self.ejecutar(ruta)
            self.assertEqual(resultado.returncode, 1)
            self.assertIn("links[0].endNode.nodeId", resultado.stdout)

    def test_nombre_interno_adaptado_a_windows(self):
        texto = (CSN / "ejemplo_replication_flow_data_product.json").read_text(encoding="utf-8")
        nombre = next(iter(json.loads(texto)["replicationflows"]))
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "replica_bdc.json"
            ruta.write_text(texto, encoding="utf-8")
            self.assertEqual(self.ejecutar(ruta).returncode, 1)
            res = self.ejecutar(ruta, "--objeto-principal", nombre)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_resumen_estructural_de_vista_y_modelo_analitico(self):
        casos = [
            ("ejemplo_vista_fact.json", "4VF_FI_REAL_VS_PLAN",
             {"elementos_csn": 36, "columnas_select_csn": 36}),
            ("ejemplo_modelo_analitico.json", "5AM_FI_REAL_VS_PLAN",
             {"elementos_csn": 36, "columnas_select_csn": 36,
              "atributos_capa_negocio": 30, "medidas_capa_negocio": 6}),
        ]
        with tempfile.TemporaryDirectory() as carpeta:
            for ejemplo, nombre, esperado in casos:
                with self.subTest(nombre=nombre):
                    ruta = Path(carpeta) / f"{nombre}.json"
                    ruta.write_bytes((CSN / ejemplo).read_bytes())
                    resultado = self.ejecutar(ruta, "--resumen")
                    self.assertEqual(resultado.returncode, 0, resultado.stderr)
                    resumen = resultado.stdout.splitlines()[0].split(": ", 1)[1]
                    datos = json.loads(resumen)
                    self.assertEqual({campo: datos[campo] for campo in esperado}, esperado)
                    self.assertEqual(datos["ejemplo_identico"], ejemplo)

    def test_evidencias_sql_cadena_y_replica(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            inventario = raiz / "inventario"
            inventario.mkdir()
            (inventario / "analytic-models.json").write_text(
                '[{"technicalName":"4VF_FI_REAL_VS_PLAN"}]', encoding="utf-8")
            casos = ("ejemplo_vista_fact", "ejemplo_task_chain", "ejemplo_replication_flow")
            resumenes = {}
            for ejemplo in casos:
                datos = (CSN / f"{ejemplo}.json").read_bytes()
                objeto = next(iter(next(iter(json.loads(datos).values()))))
                ruta = raiz / f"{objeto}.json"
                ruta.write_bytes(datos)
            resultado = self.ejecutar(raiz, "--resumen", "--inventario", str(inventario))
            self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
            for linea in resultado.stdout.splitlines():
                if ": {" in linea:
                    archivo, resumen = linea.split(": ", 1)
                    resumenes[archivo] = json.loads(resumen)
            sql = resumenes["4VF_FI_REAL_VS_PLAN.json"]["sql_estructura_csn"]
            self.assertTrue(sql["nombres_select_y_elements_coinciden"])
            self.assertTrue(sql["where_en_select"])
            cadena = resumenes["TC_FI_REAL_VS_PLAN.json"]
            tarea = cadena["tareas_con_comprobaciones_pendientes"]["muestra"][0]
            self.assertEqual(tarea["estado"], "tipos_en_conflicto")
            segunda = self.ejecutar(raiz / "TC_FI_REAL_VS_PLAN.json", "--resumen")
            evidencia = json.loads(segunda.stdout.splitlines()[0].split(": ", 1)[1])
            self.assertEqual(evidencia["muestra_tipos_coincidentes"][0]["destino"],
                             "4VF_FI_REAL_VS_PLAN")
            replica = resumenes["1RF_S4C_YY1_EJEMPLO.json"]
            self.assertEqual(replica["tareas_de_replica"]["muestra"][0]["modo_de_carga"], "INITIAL")
            self.assertEqual(replica["tareas_con_truncate"], 0)

    def test_errores_y_referencias(self):
        casos = {
            "incorrecto.json": '{"definitions":{"otro":{}}}',
            "roto.json": '{"definitions":',
            "duplicado.json": '{"definitions":{"duplicado":{},"duplicado":{}}}',
            "vacio.json": '{"taskchains":{}}',
            "raiz.json": '[]',
        }
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio)
            (ruta / "ref").mkdir()
            (ruta / "ref" / "externo.json").write_text("inválido", encoding="utf-8")
            self.assertEqual(self.ejecutar(ruta).returncode, 2)
            for nombre, texto in casos.items():
                (ruta / nombre).write_text(texto, encoding="utf-8")
            resultado = self.ejecutar(ruta)
            self.assertEqual(resultado.returncode, 1, resultado.stderr)
            self.assertIn("5 fichero(s), 5 error(es)", resultado.stdout)
            self.assertNotIn("externo.json", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
