"""Comprobaciones estructurales locales para exportaciones CSN de Datasphere."""

import argparse
from collections import Counter
import hashlib
import json
import re
from pathlib import Path

from evidencias_revision import evidencias_cadena, evidencias_replica, evidencias_sql, indexar, mapa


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


def validar_diagrama(csn, nombre):
    ajustes = csn.get("editorSettings")
    vista = ajustes.get(nombre) if isinstance(ajustes, dict) else None
    if not isinstance(vista, dict) or "uiModel" not in vista:
        return []
    ruta = f"editorSettings.{nombre}.uiModel"
    try:
        modelo = leer_json(vista["uiModel"])
    except (TypeError, ValueError, RecursionError):
        return [f"{ruta}: se esperaba JSON válido en texto"]
    contenido = modelo.get("contents") if isinstance(modelo, dict) else None
    if not isinstance(contenido, dict):
        return [f"{ruta}.contents: se esperaba un mapa de objetos"]

    errores = []
    for identificador, diagrama in contenido.items():
        if not isinstance(diagrama, dict) or diagrama.get("classDefinition") != (
            "sap.cdw.querybuilder.ui.Diagram"
        ):
            continue
        ubicacion = f"{ruta}.contents.{identificador}.symbols"
        simbolos = diagrama.get("symbols")
        if not isinstance(simbolos, dict):
            errores.append(f"{ubicacion}: se esperaba un mapa de símbolos")
            continue
        for clave in simbolos:
            simbolo = contenido.get(clave)
            if not isinstance(simbolo, dict):
                errores.append(f"{ubicacion}.{clave}: símbolo ausente en contents")
                continue
            if simbolo.get("classDefinition") != "sap.cdw.querybuilder.ui.AssociationSymbol":
                continue
            for extremo in ("sourceSymbol", "targetSymbol"):
                referencia = simbolo.get(extremo)
                if (not isinstance(referencia, str) or referencia not in simbolos
                        or not isinstance(contenido.get(referencia), dict)):
                    errores.append(f"{ubicacion}.{clave}.{extremo}: extremo ausente en el diagrama")
    return errores


def validar_cadena(cadena, nombre):
    if cadena.get("schemaVersion") != 2:
        return []
    ruta = f"taskchains.{nombre}"
    nodos, enlaces = cadena.get("nodes"), cadena.get("links")
    if not isinstance(nodos, list) or not nodos or not isinstance(enlaces, list):
        return [f"{ruta}: se esperaban listas de nodos y enlaces"]

    errores = []
    ids = set()
    for i, nodo in enumerate(nodos):
        identificador = nodo.get("id") if isinstance(nodo, dict) else None
        if type(identificador) is not int or identificador in ids:
            errores.append(f"{ruta}.nodes[{i}].id: ID inválido o duplicado")
        else:
            ids.add(identificador)
    for i, enlace in enumerate(enlaces):
        for extremo in ("startNode", "endNode"):
            nodo = enlace.get(extremo) if isinstance(enlace, dict) else None
            identificador = nodo.get("nodeId") if isinstance(nodo, dict) else None
            if type(identificador) is not int or identificador not in ids:
                errores.append(f"{ruta}.links[{i}].{extremo}.nodeId: nodo ausente")
    return errores


def huella_json(valor):
    canonico = json.dumps(valor, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonico.encode("ascii")).hexdigest()


def ejemplos_por_huella():
    ejemplos = {}
    for ruta in sorted(Path(__file__).parent.glob("ejemplo_*.json")):
        try:
            ejemplos.setdefault(huella_json(leer_json(ruta.read_text(encoding="utf-8-sig"))), ruta.name)
        except (OSError, ValueError, RecursionError):
            continue
    return ejemplos


def resumir_definicion(csn, nombre, objeto):
    resumen = {}
    patron = mapa(objeto.get("@ObjectModel.modelingPattern")).get("#")
    if isinstance(patron, str):
        resumen["patron"] = patron
    if isinstance(objeto.get("@DataWarehouse.consumption.external"), bool):
        resumen["exposicion_declarada"] = objeto["@DataWarehouse.consumption.external"]
    sql = objeto.get("@DataWarehouse.sqlEditor.query")
    if isinstance(sql, str):
        resumen["sql_editor"] = bool(sql.strip())
    elementos = objeto.get("elements")
    if isinstance(elementos, dict):
        resumen["elementos_csn"] = len(elementos)
        resumen["claves_csn"] = sum(mapa(e).get("key") is True for e in elementos.values())
        medidas = [mapa(e) for e in elementos.values() if mapa(e).get("@Analytics.measure") is True]
        if medidas:
            resumen["medidas_csn"] = len(medidas)
            funciones = Counter()
            sin_declaracion = no_interpretables = 0
            for medida in medidas:
                if "@Aggregation.default" not in medida:
                    sin_declaracion += 1
                    continue
                funcion = medida["@Aggregation.default"]
                funcion = mapa(funcion).get("#") if isinstance(funcion, dict) else funcion
                if isinstance(funcion, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,31}", funcion):
                    funciones[funcion] += 1
                else:
                    no_interpretables += 1
            resumen["medidas_sin_agregacion_declarada"] = sin_declaracion
            if funciones:
                resumen["agregaciones_declaradas"] = dict(sorted(funciones.items()))
            if no_interpretables:
                resumen["medidas_con_agregacion_no_interpretable"] = no_interpretables
    consulta = objeto.get("query")
    select = consulta.get("SELECT") if isinstance(consulta, dict) else None
    columnas = select.get("columns") if isinstance(select, dict) else None
    if isinstance(columnas, list):
        resumen["columnas_select_csn"] = len(columnas)
        fuente = mapa(select.get("from")).get("ref")
        if isinstance(fuente, list) and fuente and isinstance(fuente[0], str):
            resumen["origen_select_directo"] = fuente[0]
    capa = csn.get("businessLayerDefinitions")
    definicion = capa.get(nombre) if isinstance(capa, dict) else None
    if isinstance(definicion, dict):
        for campo, etiqueta in (("attributes", "atributos_capa_negocio"),
                                ("measures", "medidas_capa_negocio")):
            entradas = definicion.get(campo)
            if isinstance(entradas, dict):
                resumen[etiqueta] = len(entradas)
    return resumen


def cargar(ruta):
    return leer_json(ruta.read_text(encoding="utf-8-sig"))


def inspeccionar(ruta, csn, nombre=None, ejemplos=None, indice=None):
    if not isinstance(csn, dict):
        return ["la raíz debe ser un objeto JSON"], {}
    presentes = [clave for clave in CONTENEDORES if clave in csn]
    if len(presentes) != 1:
        return ["se esperaba un contenedor de objetos de Datasphere conocido"], {}
    contenedor = presentes[0]
    objetos = csn[contenedor]
    if not isinstance(objetos, dict) or not objetos:
        return [f"{contenedor}: se esperaba un mapa de objetos no vacío"], {}
    nombre = ruta.stem if nombre is None else nombre
    if nombre not in objetos:
        return [f"{contenedor}: falta el objeto principal esperado: {nombre}"], {}
    if not isinstance(objetos[nombre], dict):
        return [f"{contenedor}: la definición principal debe ser un objeto"], {}
    objeto = objetos[nombre]
    resumen = resumir_definicion(csn, nombre, objeto)
    if ejemplos is not None and (ejemplo := ejemplos.get(huella_json(csn))):
        resumen["ejemplo_identico"] = ejemplo
    errores = validar_cadena(objeto, nombre) if contenedor == "taskchains" else validar_diagrama(csn, nombre)
    if indice is not None:
        if contenedor == "taskchains":
            resumen.update(evidencias_cadena(objeto, indice))
        elif contenedor == "replicationflows":
            resumen.update(evidencias_replica(objeto, indice))
        elif resumen.get("sql_editor"):
            resumen["sql_estructura_csn"] = evidencias_sql(objeto)
    return errores, resumen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ruta", type=Path, help="directorio de desarrollo o fichero CSN")
    parser.add_argument("--objeto-principal", help="nombre técnico interno si se adaptó el nombre del archivo")
    parser.add_argument("--resumen", action="store_true", help="muestra recuentos del CSN además de los errores")
    parser.add_argument("--inventario", type=Path, help="copia local del inventario del mismo espacio")
    args = parser.parse_args()
    if args.inventario is not None and (not args.resumen or not args.inventario.is_dir()):
        parser.error("--inventario requiere --resumen y una carpeta de inventario")
    ruta = args.ruta
    if args.objeto_principal is not None and (not args.objeto_principal.strip() or not ruta.is_file()):
        parser.error("--objeto-principal requiere un nombre y un único fichero")
    if ruta.is_dir():
        ficheros = sorted(p for p in ruta.iterdir()
                          if p.is_file() and p.suffix.lower() == ".json")
    else:
        ficheros = [ruta] if ruta.is_file() and ruta.suffix.lower() == ".json" else []
    if not ficheros:
        parser.error("se requiere un fichero .json o una carpeta con CSN en su raíz")
    errores = 0
    ejemplos = ejemplos_por_huella() if args.resumen else None
    documentos, fallos = {}, {}
    for fichero in ficheros:
        try:
            documentos[fichero] = cargar(fichero)
        except json.JSONDecodeError as error:
            fallos[fichero] = f"JSON inválido (línea {error.lineno}, columna {error.colno})"
        except (OSError, ValueError, RecursionError):
            fallos[fichero] = "JSON ilegible, duplicado, no estándar o demasiado anidado"
    indice = None
    if args.resumen:
        raiz = (ruta if ruta.is_dir() else ruta.parent).resolve()
        inventario = args.inventario.resolve() if args.inventario else None
        indice, incidencias = indexar(documentos, raiz, inventario, cargar)
        if incidencias:
            print(f"Referencias locales no interpretadas: {incidencias}")
    for fichero in ficheros:
        if fichero in fallos:
            hallazgos, resumen = [fallos[fichero]], {}
        else:
            hallazgos, resumen = inspeccionar(fichero, documentos[fichero], args.objeto_principal,
                                              ejemplos, indice)
        if args.resumen and resumen:
            print(f"{fichero.name}: {json.dumps(resumen, separators=(',', ':'))}")
        for mensaje in hallazgos:
            print(f"{fichero.name}: {mensaje}")
            errores += 1
    print(f"{len(ficheros)} fichero(s), {errores} error(es) estructurales.")
    return int(errores > 0)


if __name__ == "__main__":
    raise SystemExit(main())
