import argparse
import json
from pathlib import Path
import re


TIPOS_CLI = (
    "local-tables", "remote-tables", "views", "analytic-models", "replication-flows",
    "transformation-flows", "data-flows", "task-chains", "data-access-controls",
)


def dentro_de(ruta, carpeta):
    return ruta.resolve().is_relative_to(carpeta)


def resumir_exportacion(archivo, objeto):
    registros = json.loads(archivo.read_text(encoding="utf-8-sig"))
    if not isinstance(registros, list):
        raise ValueError("se esperaba una lista exportada por el CLI")
    unicos = {}
    sin_nombre = 0
    for registro in registros:
        nombre = registro.get("technicalName") if isinstance(registro, dict) else None
        if not isinstance(nombre, str) or not nombre.strip():
            sin_nombre += 1
            continue
        dato = {"technicalName": nombre}
        etiqueta = registro.get("businessName")
        if isinstance(etiqueta, str) and etiqueta:
            dato["businessName"] = etiqueta
        unicos.setdefault(nombre, dato)

    resultado = {"objetos_distintos": len(unicos), "ejemplos": sorted(unicos)[:3]}
    if objeto:
        if objeto in unicos:
            resultado["coincidencia"] = unicos[objeto]
    if sin_nombre:
        resultado["registros_sin_nombre"] = sin_nombre
    duplicados = len(registros) - sin_nombre - len(unicos)
    if duplicados:
        resultado["registros_duplicados"] = duplicados
    return resultado


def antecedentes(espacio, objeto):
    patron = re.compile(r"(?<![\w/.:])" + re.escape(objeto) + r"(?![\w/.:])", re.IGNORECASE)
    encontrados = []
    omitidos = []
    total = 0
    for archivo in sorted(espacio.glob("*/README.md")):
        if not dentro_de(archivo, espacio) or archivo.parent.name in {"inventario", "documentacion"}:
            continue
        try:
            with archivo.open(encoding="utf-8-sig") as fuente:
                for numero, linea in enumerate(fuente, 1):
                    coincidencia = patron.search(linea)
                    if coincidencia is None:
                        continue
                    total += 1
                    if len(encontrados) < 8:
                        inicio = max(0, coincidencia.start() - 70)
                        fin = coincidencia.end() + 140
                        encontrados.append({"archivo": archivo.relative_to(espacio).as_posix(),
                                            "linea": numero, "extracto": linea[inicio:fin].strip()})
        except (OSError, UnicodeError):
            omitidos.append(archivo.relative_to(espacio).as_posix())
    resultado = {"coincidencias": total, "extractos": encontrados}
    if omitidos:
        resultado["archivos_ilegibles"] = omitidos
    return resultado


def resumir(espacio, objeto=None):
    inventario = espacio / "inventario"
    if not inventario.is_dir() or not dentro_de(inventario, espacio):
        raise ValueError("se requiere un directorio local inventario dentro del espacio")
    resultado = {"espacio": espacio.name, "tipos": {}, "sin_exportacion": [], "errores": {}}
    for tipo in TIPOS_CLI:
        archivo = inventario / f"{tipo}.json"
        if not dentro_de(archivo, inventario.resolve()):
            resultado["errores"][tipo] = "exportación fuera del inventario"
        elif not archivo.exists():
            resultado["sin_exportacion"].append(tipo)
        else:
            try:
                resultado["tipos"][tipo] = resumir_exportacion(archivo, objeto)
            except (OSError, ValueError, RecursionError):
                resultado["errores"][tipo] = "exportación ilegible o con formato no compatible"
    if objeto:
        resultado["objeto_buscado"] = objeto
        resultado["antecedentes"] = antecedentes(espacio, objeto)
    return resultado


def main():
    parser = argparse.ArgumentParser(description="Resume el inventario exportado de un espacio, sin consultar SAP.")
    parser.add_argument("espacio", type=Path)
    parser.add_argument("--objeto", help="nombre técnico exacto para buscar en el inventario y los README")
    args = parser.parse_args()
    if args.objeto is not None and not args.objeto.strip():
        parser.error("--objeto debe contener un nombre técnico")
    try:
        resultado = resumir(args.espacio.resolve(), args.objeto)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(resultado, ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
