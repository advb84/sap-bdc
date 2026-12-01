import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CSN = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/csn"


class AlcanceRevisionTest(unittest.TestCase):
    def ejecutar(self, desarrollo, opcion, huellas):
        r = subprocess.run([sys.executable, "-B", str(CSN / "alcance_revision.py"),
                            str(desarrollo), opcion, str(huellas)],
                           capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_geometria_expresiones_y_referencias(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            dibujo = json.loads((CSN / "ejemplo_vista_grafica_join.json").read_text(encoding="utf-8"))
            nombre = next(iter(dibujo["definitions"]))
            ruta = raiz / f"{nombre}.json"
            huellas = raiz / "revision_csn_prueba.huellas"
            ruta.write_text(json.dumps(dibujo), encoding="utf-8")
            self.ejecutar(raiz, "--guardar", huellas)

            def comparar():
                return json.loads(self.ejecutar(raiz, "--comparar", huellas))

            self.assertEqual(comparar()["alcance"], "sin_cambios_detectados")
            ajustes = dibujo["editorSettings"][nombre]
            ui = json.loads(ajustes["uiModel"])
            simbolo = next(o for o in ui["contents"].values()
                           if o["classDefinition"].endswith(".EntitySymbol"))
            simbolo["x"] += 20
            ajustes["uiModel"] = json.dumps(ui)
            ruta.write_text(json.dumps(dibujo), encoding="utf-8")
            resultado = comparar()
            self.assertEqual(resultado["alcance"], "solo_geometria")
            self.assertEqual(resultado["visuales"], [ruta.name])

            enlace = next(o for o in ui["contents"].values()
                          if o["classDefinition"].endswith(".AssociationSymbol"))
            enlace["targetSymbol"] = enlace["sourceSymbol"]
            ajustes["uiModel"] = json.dumps(ui)
            ruta.write_text(json.dumps(dibujo), encoding="utf-8")
            self.assertEqual(comparar()["alcance"], "revisar_cambios_y_dependientes")

            (raiz / "ref").mkdir()
            (raiz / "ref" / "origen.json").write_text("{}", encoding="utf-8")
            self.assertEqual(comparar()["alcance"], "revisar_contexto_y_dependencias")
