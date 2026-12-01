import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest


CSN = Path(__file__).resolve().parents[1] / "plugins/sap-bdc/referencias/csn"
sys.path.insert(0, str(CSN))
from vista_grafica import build_view, reordenar_vista


def diagrama(csn, nombre):
    return json.loads(csn["editorSettings"][nombre]["uiModel"])["contents"]


class DistribucionGraficaTest(unittest.TestCase):
    def comprobar_geometria(self, objetos):
        dibujo = next(objeto for objeto in objetos.values()
                      if objeto["classDefinition"].endswith(".Diagram"))
        cajas, enlaces = {}, []
        for clave in dibujo["symbols"]:
            simbolo = objetos[clave]
            if simbolo["classDefinition"].endswith(".AssociationSymbol"):
                enlaces.append(simbolo)
            else:
                x, y = simbolo["x"], simbolo["y"]
                cajas[clave] = (x, y, x + simbolo.get("width", 48), y + simbolo.get("height", 32))

        for clave, (x, y, xx, yy) in cajas.items():
            for otra, (a, b, aa, bb) in cajas.items():
                if otra != clave:
                    self.assertFalse(x < aa and a < xx and y < bb and b < yy,
                                     (objetos[clave].get("object"), objetos[otra].get("object")))

        for enlace in enlaces:
            origen, destino = enlace["sourceSymbol"], enlace["targetSymbol"]
            puntos = [tuple(map(int, punto.split(","))) for punto in enlace["points"].split()]
            self.assertEqual(puntos[0][0], cajas[origen][2])
            self.assertEqual(puntos[-1][0], cajas[destino][0])
            self.assertLess(puntos[0][0], puntos[-1][0])
            for (x, y), (xx, yy) in zip(puntos, puntos[1:]):
                self.assertTrue(x == xx or y == yy)
                for clave, (a, b, aa, bb) in cajas.items():
                    if clave in (origen, destino):
                        continue
                    if x == xx:
                        invade = a < x < aa and min(y, yy) < bb and b < max(y, yy)
                    else:
                        invade = b < y < bb and min(x, xx) < aa and a < max(x, xx)
                    self.assertFalse(invade, (enlace, clave))

    def test_generador_une_ramas_por_tamano_y_lado_del_join(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "ORIGEN.json"
            ruta.write_text(json.dumps({"definitions": {"ORIGEN": {"elements": {
                "K": {"type": "cds.Integer", "key": True},
            }}}}), encoding="utf-8")

            def origen(clave):
                return {"id": clave, "tipo": "origen", "nombre": "ORIGEN", "csn": ruta}

            def join(clave, izq, der):
                return {"id": clave, "tipo": "join", "izq": izq, "der": der, "on": [("K", "K")]}

            def proyeccion(clave, entrada):
                return {"id": clave, "tipo": "proyeccion", "entrada": entrada, "quitar": ["K#2"]}

            ramas = [
                origen("D"), origen("C"), origen("B"), origen("A"),
                join("AB", "A", "B"), proyeccion("PAB", "AB"),
                join("CD", "C", "D"), proyeccion("PCD", "CD"),
                join("FINAL", "PAB", "PCD"), proyeccion("PFINAL", "FINAL"),
            ]
            casos = [
                [origen("A"), proyeccion("P", "A")],
                [origen("A"), origen("B"), origen("C"),
                 {"id": "U", "tipo": "union", "entradas": ["A", "B", "C"]}],
                ramas,
            ]
            for nodos in casos:
                with self.subTest(fin=nodos[-1]["id"]):
                    nombre = "3VR_FI_PRUEBA"
                    csn = build_view({"nombre": nombre, "label": "Prueba", "semantica": "relacional",
                                      "nodos": nodos})
                    elementos = diagrama(csn, nombre)
                    self.comprobar_geometria(elementos)
                    simbolo_de = {e["object"]: e for e in elementos.values() if "object" in e}
                    for clave, objeto in elementos.items():
                        if objeto["classDefinition"].endswith(".Join"):
                            izq = simbolo_de[objeto["leftInput"]]
                            der = simbolo_de[objeto["rightInput"]]
                            self.assertLess(izq["y"], der["y"])
                            self.assertEqual(simbolo_de[clave]["x"] - izq["x"] - izq.get("width", 48), 56)

    def test_reordenar_exportaciones_preserva_contenido_y_es_idempotente(self):
        for ruta in sorted(CSN.glob("ejemplo_vista_grafica*.json")):
            with self.subTest(ruta=ruta.name):
                csn = json.loads(ruta.read_text(encoding="utf-8-sig"))
                original = copy.deepcopy(csn)
                nombre = next(iter(csn["definitions"]))
                reordenar_vista(csn, nombre)
                actual = diagrama(csn, nombre)
                self.comprobar_geometria(actual)
                antes = json.loads(original["editorSettings"][nombre]["uiModel"])
                despues = json.loads(csn["editorSettings"][nombre]["uiModel"])
                for modelo in (antes, despues):
                    dibujo = next(o for o in modelo["contents"].values()
                                 if o["classDefinition"].endswith(".Diagram"))
                    for clave in dibujo["symbols"]:
                        simbolo = modelo["contents"][clave]
                        for propiedad in ("x", "y", "points"):
                            simbolo.pop(propiedad, None)
                self.assertEqual(antes, despues)
                ui = csn["editorSettings"][nombre]["uiModel"]
                csn["editorSettings"][nombre]["uiModel"] = original["editorSettings"][nombre]["uiModel"]
                self.assertEqual(original, csn)
                reordenar_vista(csn, nombre)
                self.assertEqual(ui, csn["editorSettings"][nombre]["uiModel"])
