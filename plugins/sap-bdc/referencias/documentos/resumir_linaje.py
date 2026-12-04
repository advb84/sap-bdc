import argparse
from collections import defaultdict, deque
import json
from pathlib import Path


SECCIONES = ("definitions", "replicationflows", "transformationflows", "dataflows",
             "taskchains", "repositoryPackages")


def mapa(valor):
    return valor if isinstance(valor, dict) else {}


def lista(valor):
    return valor if isinstance(valor, list) else []


def identificador(valor):
    valor = mapa(valor).get("id") if isinstance(valor, dict) else valor
    return valor if isinstance(valor, str) and valor else None


def fuentes_consulta(valor):
    consulta = mapa(valor)
    ref = lista(consulta.get("ref"))
    if ref and (fuente := identificador(ref[0])):
        yield fuente
    if "SELECT" in consulta:
        yield from fuentes_consulta(mapa(consulta["SELECT"]).get("from"))
    if "SET" in consulta:
        for entrada in lista(mapa(consulta["SET"]).get("args")):
            yield from fuentes_consulta(entrada)
    if "join" in consulta:
        for entrada in lista(consulta.get("args")):
            yield from fuentes_consulta(entrada)


def referencias(nombre, objeto, csn):
    for fuente in fuentes_consulta(objeto.get("query")):
        yield "origen", fuente
    capa = mapa(mapa(csn.get("businessLayerDefinitions")).get(nombre))
    fuentes = mapa(capa.get("sourceModel"))
    for grupo in ("factSources", "dimensionSources"):
        for fuente in mapa(fuentes.get(grupo)).values():
            destino = mapa(mapa(fuente).get("dataEntity")).get("key")
            if destino := identificador(destino):
                yield "origen", destino
    for elemento in mapa(objeto.get("elements")).values():
        if destino := identificador(mapa(elemento).get("target")):
            yield "asociacion", destino
    for nodo in lista(objeto.get("nodes")):
        destino = mapa(mapa(nodo).get("taskIdentifier")).get("objectId")
        if destino := identificador(destino):
            yield "tarea", destino


def detalle_definicion(objeto):
    elementos = mapa(objeto.get("elements"))
    detalle = {}
    campos = {
        "claves": [nombre for nombre, elem in elementos.items() if mapa(elem).get("key") is True],
        "medidas": [nombre for nombre, elem in elementos.items()
                    if mapa(elem).get("@Analytics.measure") is True or "@Aggregation.default" in mapa(elem)],
        "parametros": list(mapa(objeto.get("params"))),
    }
    for etiqueta, nombres in campos.items():
        if nombres:
            detalle[etiqueta] = {"total": len(nombres), "muestra": nombres[:8]}
    for anotacion, etiqueta in (
        ("@DataWarehouse.consumption.external", "exposicion_declarada"),
        ("@DataWarehouse.dataAccessControl", "dac_declarado"),
    ):
        if anotacion in objeto:
            detalle[etiqueta] = bool(objeto[anotacion])
    query = mapa(objeto.get("query"))
    if query:
        pendientes = [query]
        joins = defaultdict(int)
        filtros = 0
        while pendientes:
            nodo = mapa(pendientes.pop())
            if isinstance(nodo.get("join"), str):
                joins[nodo["join"]] += 1
            if nodo.get("where") or nodo.get("having"):
                filtros += 1
            pendientes.extend(nodo[k] for k in ("SELECT", "SET", "from") if k in nodo)
            pendientes.extend(lista(nodo.get("args")))
        detalle["consulta"] = {"joins": dict(joins), "bloques_con_filtros": filtros}
    return detalle


def cargar(carpeta, detalle=False):
    objetos = []
    incidencias = []
    archivo_tipos = carpeta / "_tipos.json"
    tipos = {}
    if archivo_tipos.is_file() and archivo_tipos.resolve().parent == carpeta:
        try:
            tipos = mapa(leer(archivo_tipos))
        except (OSError, ValueError, RecursionError):
            incidencias.append({"archivo": archivo_tipos.name, "motivo": "metadatos ilegibles"})
    for ruta in sorted(carpeta.glob("*.json")):
        if ruta.name.startswith("_") or ruta.resolve().parent != carpeta:
            continue
        try:
            csn = mapa(leer(ruta))
        except (OSError, ValueError, RecursionError):
            incidencias.append({"archivo": ruta.name, "motivo": "JSON ilegible"})
            continue
        secciones = [seccion for seccion in SECCIONES if mapa(csn.get(seccion))]
        if not secciones:
            incidencias.append({"archivo": ruta.name, "motivo": "sin objetos CSN reconocidos"})
        for seccion in secciones:
            for nombre, objeto in csn[seccion].items():
                if not isinstance(objeto, dict):
                    incidencias.append({"archivo": ruta.name, "motivo": "definición inválida"})
                    continue
                tipo = lista(tipos.get(nombre))
                ficha = {"archivo": ruta.name, "nombre": nombre,
                         "tipo": tipo[1] if len(tipo) >= 2 else objeto.get("kind", seccion)}
                if tipo and isinstance(tipo[0], str):
                    ficha["espacio"] = tipo[0]
                for clave, etiqueta in (("@EndUserText.label", "etiqueta"),
                                        ("@ObjectModel.modelingPattern", "semantica")):
                    valor = objeto.get(clave)
                    valor = mapa(valor).get("#") if isinstance(valor, dict) else valor
                    if isinstance(valor, str):
                        ficha[etiqueta] = valor
                if isinstance(objeto.get("elements"), dict):
                    ficha["elementos"] = len(objeto["elements"])
                if detalle and seccion == "definitions":
                    evidencia = detalle_definicion(objeto)
                    if evidencia:
                        ficha["evidencia"] = evidencia
                if seccion == "replicationflows":
                    tareas = lista(mapa(objeto.get("contents")).get("replicationTasks"))
                    ficha["replicaciones"] = [
                        {clave: valor for clave, valor in {
                            "origen_externo": mapa(mapa(tarea).get("sourceObject")).get("name"),
                            "destino_declarado": mapa(mapa(tarea).get("targetObject")).get("name"),
                            "modo": mapa(tarea).get("loadType"),
                        }.items() if isinstance(valor, str)}
                        for tarea in tareas
                    ]
                objetos.append((ficha, sorted(set(referencias(nombre, objeto, csn)))))
    return objetos, incidencias


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def resumir(carpeta, raices, consumidores=False, *, detalle=False):
    if not carpeta.is_dir():
        raise ValueError("se requiere un directorio con las exportaciones CSN")
    objetos, incidencias = cargar(carpeta, detalle)
    indice = defaultdict(list)
    calificados = defaultdict(list)
    for i, (ficha, _) in enumerate(objetos):
        indice[ficha["nombre"]].append(i)
        if "espacio" in ficha:
            calificados[f'{ficha["espacio"]}.{ficha["nombre"]}'].append(i)

    def destino(nombre, espacio=None):
        candidatos = indice.get(nombre, [])
        if espacio:
            locales = [i for i in candidatos if objetos[i][0].get("espacio") == espacio]
            candidatos = locales or [i for i in candidatos if "espacio" not in objetos[i][0]]
        candidatos = set(candidatos).union(calificados.get(nombre, ()))
        return next(iter(candidatos)) if len(candidatos) == 1 else None

    elegidos = set()
    pendientes = deque()
    for nombre in raices:
        i = destino(nombre)
        if i is None:
            incidencias.append({"raiz": nombre, "motivo": "ausente o ambigua"})
        else:
            pendientes.append(i)

    relaciones = []
    inversas = defaultdict(set)
    for i, (ficha, refs) in enumerate(objetos):
        aristas = [(clase, nombre, destino(nombre, ficha.get("espacio"))) for clase, nombre in refs]
        relaciones.append(aristas)
        for _, _, fuente in aristas:
            if fuente is not None and fuente != i:
                inversas[fuente].add(i)

    if not raices:
        elegidos.update(range(len(objetos)))
    elif consumidores:
        # Se añaden los consumidores del alcance inicial, no los de cada ancestro.
        descendientes = set(pendientes)
        cola = deque(pendientes)
        while cola:
            nuevos = inversas[cola.popleft()] - descendientes
            descendientes.update(nuevos)
            cola.extend(sorted(nuevos))
        pendientes.extend(sorted(descendientes))

    while pendientes:
        i = pendientes.popleft()
        if i in elegidos:
            continue
        elegidos.add(i)
        pendientes.extend(j for _, _, j in relaciones[i] if j is not None and j != i)

    fichas = []
    enlaces = []
    for i in sorted(elegidos):
        ficha = objetos[i][0]
        fichas.append({"id": i, **ficha})
        for clase, nombre, fuente in relaciones[i]:
            if fuente == i:
                continue
            enlace = {"destino": i, "clase": clase}
            if fuente is None:
                enlace.update(referencia=nombre, estado="ausente_o_ambigua")
            else:
                enlace["origen"] = fuente
            enlaces.append(enlace)
    return {"objetos": fichas, "enlaces": enlaces, "incidencias": incidencias}


def main():
    parser = argparse.ArgumentParser(description="Resume el linaje de los CSN locales sin consultar SAP.")
    parser.add_argument("carpeta", type=Path)
    parser.add_argument("--raiz", action="append", default=[], help="nombre técnico o ESPACIO.nombre")
    parser.add_argument("--consumidores", action="store_true", help="incluye consumidores ya exportados")
    parser.add_argument("--detalle", action="store_true", help="añade evidencia acotada para documentación")
    args = parser.parse_args()
    try:
        resultado = resumir(args.carpeta.resolve(), args.raiz, args.consumidores, detalle=args.detalle)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(resultado, ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
