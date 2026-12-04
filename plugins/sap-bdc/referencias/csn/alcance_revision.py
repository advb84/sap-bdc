import argparse
import hashlib
import json
from pathlib import Path

from validar_csn import huella_json, leer_json


def huella_archivo(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def huella_sin_geometria(ruta):
    try:
        csn = leer_json(ruta.read_text(encoding="utf-8-sig"))
        ajustes = csn['editorSettings'][ruta.stem]
        modelo = leer_json(ajustes['uiModel'])
        contenido = modelo['contents']
        diagramas = [x for x in contenido.values()
                     if x.get('classDefinition') == 'sap.cdw.querybuilder.ui.Diagram']
        if not diagramas:
            return None
        for diagrama in diagramas:
            for clave in diagrama['symbols']:
                simbolo = contenido[clave]
                if simbolo.get('classDefinition') == 'sap.cdw.querybuilder.ui.AssociationSymbol':
                    simbolo.pop('points', None)
                elif 'object' in simbolo:
                    simbolo.pop('x', None)
                    simbolo.pop('y', None)
        ajustes['uiModel'] = modelo
        return huella_json(csn)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None


def registrar(raiz, inventario=None):
    if not raiz.is_dir():
        raise ValueError("se requiere un directorio de desarrollo")
    objetivos = {}
    contexto = {}
    for ruta in sorted(raiz.iterdir()):
        if not ruta.is_file() or ruta.resolve().parent != raiz:
            continue
        if ruta.suffix.lower() == ".json":
            objetivos[ruta.name] = {"archivo": huella_archivo(ruta),
                                    "sin_geometria": huella_sin_geometria(ruta)}
        elif ruta.suffix.lower() in {".md", ".py", ".sql"} and not ruta.name.startswith("revision_csn_"):
            contexto[ruta.name] = huella_archivo(ruta)
    if not objetivos:
        raise ValueError("el desarrollo no contiene CSN en su raíz")
    for ruta in sorted((raiz / "ref").rglob("*.json")):
        if ruta.is_file() and ruta.resolve().is_relative_to(raiz):
            contexto[ruta.relative_to(raiz).as_posix()] = huella_archivo(ruta)
    if inventario:
        if not inventario.is_dir():
            raise ValueError("no existe la copia de inventario indicada")
        contexto["inventario"] = str(inventario)
        for ruta in sorted(inventario.glob("*.json")):
            if ruta.is_file() and ruta.resolve().parent == inventario:
                contexto[f"inventario/{ruta.name}"] = huella_archivo(ruta)
    referencias = Path(__file__).resolve().parents[1]
    reglas = referencias / "reglas-operativas.md"
    norma = referencias / "nomenclatura.md"
    workspace_tenant = raiz.parent.parent.parent
    norma_cliente = workspace_tenant / "docs" / "nomenclatura.md"
    contexto["plugin/reglas_operativas"] = huella_archivo(reglas)
    contexto["plugin/nomenclatura"] = huella_archivo(norma)
    contexto["plugin/revisor"] = huella_archivo(referencias.parent / "agents/revisor-csn.md")
    if raiz.parent.parent.name.lower() == "espacios" and norma_cliente.is_file():
        contexto["tenant/nomenclatura"] = huella_archivo(norma_cliente)
    return {"version": 1, "desarrollo": str(raiz), "objetivos": objetivos, "contexto": contexto}


def comparar(anterior, actual):
    if (anterior.get("version") != actual["version"]
            or anterior.get("desarrollo") != actual["desarrollo"]):
        raise ValueError("las huellas no corresponden a este desarrollo o versión")
    previos, actuales = anterior["objetivos"], actual["objetivos"]
    nuevos = sorted(actuales.keys() - previos.keys())
    eliminados = sorted(previos.keys() - actuales.keys())
    cambios_contexto = sorted(k for k in anterior["contexto"].keys() | actual["contexto"].keys()
                             if anterior["contexto"].get(k) != actual["contexto"].get(k))
    visuales, otros = [], []
    for nombre in sorted(previos.keys() & actuales.keys()):
        antes, despues = previos[nombre], actuales[nombre]
        if antes["archivo"] == despues["archivo"]:
            continue
        if antes["sin_geometria"] and antes["sin_geometria"] == despues["sin_geometria"]:
            visuales.append(nombre)
        else:
            otros.append(nombre)
    if cambios_contexto or nuevos or eliminados:
        alcance = "revisar_contexto_y_dependencias"
    elif otros:
        alcance = "revisar_cambios_y_dependientes"
    elif visuales:
        alcance = "solo_geometria"
    else:
        alcance = "sin_cambios_detectados"
    return {"alcance": alcance, "visuales": visuales, "otros": otros, "nuevos": nuevos,
            "eliminados": eliminados, "contexto_modificado": cambios_contexto}


def main():
    parser = argparse.ArgumentParser(description="Delimita el alcance de una segunda revisión local de CSN.")
    parser.add_argument("desarrollo", type=Path)
    parser.add_argument("--inventario", type=Path)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--guardar", type=Path, help="fichero nuevo de huellas")
    grupo.add_argument("--comparar", type=Path, help="huellas de la revisión anterior")
    args = parser.parse_args()
    try:
        raiz = args.desarrollo.resolve()
        actual = registrar(raiz, args.inventario.resolve() if args.inventario else None)
        if args.guardar:
            with args.guardar.open("x", encoding="utf-8") as salida:
                json.dump(actual, salida, ensure_ascii=True)
            print(args.guardar)
        else:
            anterior = leer_json(args.comparar.read_text(encoding="utf-8-sig"))
            print(json.dumps(comparar(anterior, actual), ensure_ascii=True, separators=(",", ":")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
