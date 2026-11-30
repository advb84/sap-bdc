import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CSN = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/csn"


class ValidarCsnTest(unittest.TestCase):
    def ejecutar(self, ruta):
        return subprocess.run(
            [sys.executable, "-B", str(CSN / "validar_csn.py"), str(ruta)],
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
