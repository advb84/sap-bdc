"""Comprobaciones estructurales locales para exportaciones CSN de Datasphere."""

import argparse
import json
from pathlib import Path


CONTENEDORES = (
    "definitions", "dataflows", "replicationflows", "transformationflows",
    "taskchains", "repositoryPackages",
)


def objeto_sin_duplicados(pares):
    objeto = {}
    for clave, valor in pares:
        if clave in objeto:
            raise ValueError("clave JSON duplicada")
        objeto[clave] = valor
    return objeto


def constante_invalida(_):
    raise ValueError("constante JSON no válida")


def leer_json(texto):
    return json.loads(texto, object_pairs_hook=objeto_sin_duplicados,
                      parse_constant=constante_invalida)


def validar(ruta):
    try:
        csn = leer_json(ruta.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        return [f"JSON inválido (línea {error.lineno}, columna {error.colno})"]
    except (OSError, ValueError, RecursionError):
        return ["JSON ilegible, duplicado, no estándar o demasiado anidado"]

    if not isinstance(csn, dict):
        return ["la raíz debe ser un objeto JSON"]
    presentes = [clave for clave in CONTENEDORES if clave in csn]
    if len(presentes) != 1:
        return ["se esperaba un contenedor de objetos de Datasphere conocido"]
    contenedor = presentes[0]
    objetos = csn[contenedor]
    if not isinstance(objetos, dict) or not objetos:
        return [f"{contenedor}: se esperaba un mapa de objetos no vacío"]
    if ruta.stem not in objetos:
        return [f"{contenedor}: falta el objeto principal con el nombre del fichero"]
    if not isinstance(objetos[ruta.stem], dict):
        return [f"{contenedor}: la definición principal debe ser un objeto"]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ruta", type=Path, help="directorio de desarrollo o fichero CSN")
    args = parser.parse_args()
    ruta = args.ruta
    if ruta.is_dir():
        ficheros = sorted(p for p in ruta.iterdir()
                          if p.is_file() and p.suffix.lower() == ".json")
    else:
        ficheros = [ruta] if ruta.is_file() and ruta.suffix.lower() == ".json" else []
    if not ficheros:
        parser.error("se requiere un fichero .json o una carpeta con CSN en su raíz")
    errores = 0
    for fichero in ficheros:
        for mensaje in validar(fichero):
            print(f"{fichero.name}: {mensaje}")
            errores += 1
    print(f"{len(ficheros)} fichero(s), {errores} error(es) estructurales.")
    return int(errores > 0)


if __name__ == "__main__":
    raise SystemExit(main())
