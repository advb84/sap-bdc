import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/afo/fuentes_afo.py"


class ResumenAfoTest(unittest.TestCase):
    def test_resumen_agrupado_conserva_los_archivos_completos(self):
        xml = ('<Application xmlns="http://www.sap.com/ip/bi/pioneer/excel/application">'
               '<DataProvider><Key>DP1</Key><DataSourceInfo><Id>CONTROL/VISTA</Id>'
               '<Name>Saldos</Name><Type>DwcDataset</Type></DataSourceInfo></DataProvider>'
               '</Application>')
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            entrada = raiz / "libros"
            entrada.mkdir()
            for nombre in ("libro-a.xlsx", "libro-b.xlsx"):
                with zipfile.ZipFile(entrada / nombre, "w") as libro:
                    libro.writestr("xl/customProperty1.bin", xml.encode("utf-16-le"))
            salida = raiz / "detalle"
            r = subprocess.run([sys.executable, "-B", str(SCRIPT), str(entrada), str(salida), "--resumen"],
                               capture_output=True, text=True, check=False)
            self.assertEqual(r.returncode, 0, r.stderr)
            resumen = json.loads(r.stdout)
            self.assertEqual(resumen["libros"], 2)
            self.assertEqual(resumen["fuentes_distintas"], 1)
            self.assertEqual(resumen["muestra_fuentes"][0]["libros"], 2)
            for sufijo in (".md", ".json", ".csv"):
                self.assertTrue(salida.with_suffix(sufijo).is_file())
