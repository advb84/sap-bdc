from pathlib import Path
import sys
import unittest


CSN = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/csn"
sys.path.insert(0, str(CSN))
from evidencia_filtros import filtro_csn, filtro_sql
from validar_csn import cargar, inspeccionar


class EvidenciaSqlTest(unittest.TestCase):
    def test_where_y_agregaciones_del_ejemplo(self):
        ruta = CSN / "ejemplo_vista_fact.json"
        datos = cargar(ruta)
        nombre = next(iter(datos["definitions"]))
        errores, resumen = inspeccionar(ruta, datos, nombre, indice={})
        self.assertEqual(errores, [])
        self.assertEqual(resumen["agregaciones_declaradas"], {"SUM": 6})
        sql = resumen["sql_estructura_csn"]
        self.assertEqual(sql["filtro_select_csn"],
                         {"estado": "extraido", "condicion": [{"ref": ["Ledger"]}, "=", {"val": "0L"}]})
        self.assertEqual(sql["filtro_sql_editor"],
                         {"estado": "extraido", "condicion": "\"Ledger\" = '0L'"})

    def test_sql_ignora_where_en_comentarios_literales_y_subconsultas(self):
        sql = """SELECT 'where orden' AS X FROM (SELECT * FROM T WHERE Z = 'ORDER BY')
                 -- WHERE no es una cláusula aquí
                 WHERE "Ledger" = 'O''R' AND N IN (SELECT N FROM B WHERE Y = 4)
                 ORDER BY 1;"""
        self.assertEqual(filtro_sql(sql), {
            "estado": "extraido",
            "condicion": "\"Ledger\" = 'O''R' AND N IN ( SELECT N FROM B WHERE Y = 4 )",
        })

    def test_sql_compuesto_invalido_o_con_datos_sensibles(self):
        for sql in ("SELECT * FROM T WHERE A=1 UNION SELECT * FROM B",
                    "WITH Q AS (SELECT * FROM A) SELECT * FROM Q WHERE A=1",
                    "SELECT * FROM T WHERE A='sin cerrar", "SELECT (* FROM A",
                    "SELECT * FROM T; SELECT * FROM B"):
            with self.subTest(sql=sql):
                self.assertEqual(filtro_sql(sql)["estado"], "requiere_revision")
        self.assertEqual(filtro_sql("SELECT * FROM T")["estado"], "sin_where_principal")
        self.assertEqual(filtro_sql("SELECT * FROM T WHERE client_secret='dato'")["estado"],
                         "omitido_por_posible_dato_sensible")
        resultado = filtro_csn([{"ref": ["P"]}, "=", {"val": "x" * 800}])
        self.assertEqual(resultado["estado"], "excede_limite")
        self.assertNotIn("condicion", resultado)

    def test_recuento_de_funciones_mixtas_y_no_interpretables(self):
        datos = {"definitions": {"V": {"elements": {
            clave: {"@Analytics.measure": True, **anotaciones}
            for clave, anotaciones in {
                "A": {"@Aggregation.default": {"#": "SUM"}},
                "B": {"@Aggregation.default": "MAX"},
                "C": {},
                "D": {"@Aggregation.default": {"xpr": ["?"]}},
            }.items()
        }}}}
        _, resumen = inspeccionar(Path("V.json"), datos)
        self.assertEqual(resumen["agregaciones_declaradas"], {"MAX": 1, "SUM": 1})
        self.assertEqual(resumen["medidas_sin_agregacion_declarada"], 1)
        self.assertEqual(resumen["medidas_con_agregacion_no_interpretable"], 1)
