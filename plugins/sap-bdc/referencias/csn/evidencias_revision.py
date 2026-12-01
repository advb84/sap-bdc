"""Evidencia local y acotada para revisar definiciones CSN."""

from collections import defaultdict

from evidencia_filtros import filtro_csn, filtro_sql


LIMITE = 8
TIPOS_INVENTARIO = (
    "views", "analytic-models", "local-tables", "remote-tables", "task-chains",
    "replication-flows", "data-flows", "transformation-flows", "data-access-controls",
)
TIPOS_CONTENEDOR = {
    "taskchains": "task-chains", "replicationflows": "replication-flows",
    "dataflows": "data-flows", "transformationflows": "transformation-flows",
}
APLICACIONES = {
    "VIEWS": "views", "TASK_CHAINS": "task-chains", "REPLICATION_FLOWS": "replication-flows",
    "DATA_FLOWS": "data-flows", "TRANSFORMATION_FLOWS": "transformation-flows",
}


def mapa(valor):
    return valor if isinstance(valor, dict) else {}


def lista(valor):
    return valor if isinstance(valor, list) else []


def identificador(valor):
    return valor if isinstance(valor, str) and 0 < len(valor) <= 160 else None


def muestra(valores):
    return {"total": len(valores), "muestra": valores[:LIMITE]}


def clase_objeto(csn, seccion, nombre, definicion):
    if seccion != "definitions":
        return TIPOS_CONTENEDOR.get(seccion)
    if nombre in mapa(csn.get("businessLayerDefinitions")):
        return "analytic-models"
    if mapa(definicion.get("query")):
        return "views"
    if definicion.get("@DataWarehouse.remote.connection"):
        return "remote-tables"
    return None


def indexar(documentos, raiz, inventario, leer):
    indice = defaultdict(set)
    incidencias = 0

    def registrar(csn, archivo):
        csn = mapa(csn)
        for seccion in ("definitions", *TIPOS_CONTENEDOR):
            for nombre, objeto in mapa(csn.get(seccion)).items():
                if isinstance(objeto, dict):
                    tipo = clase_objeto(csn, seccion, nombre, objeto)
                    indice[nombre].add((archivo, tipo))

    for ruta, csn in documentos.items():
        registrar(csn, ruta.name)
    referencias = raiz / "ref"
    cargados = {ruta.resolve() for ruta in documentos}
    carpetas = [(raiz, "")]
    if referencias.resolve().parent == raiz:
        carpetas.append((referencias, "ref/"))
    for carpeta, prefijo in carpetas:
        for archivo in sorted(carpeta.glob("*.json")):
            resuelto = archivo.resolve()
            if not archivo.is_file() or resuelto.parent != carpeta or resuelto in cargados:
                continue
            try:
                registrar(leer(archivo), prefijo + archivo.name)
            except (OSError, ValueError, RecursionError):
                incidencias += 1
    if inventario is not None:
        for tipo in TIPOS_INVENTARIO:
            archivo = inventario / f"{tipo}.json"
            if not archivo.is_file() or archivo.resolve().parent != inventario:
                continue
            try:
                objetos = leer(archivo)
                if not isinstance(objetos, list):
                    incidencias += 1
                    continue
                for objeto in objetos:
                    if nombre := identificador(mapa(objeto).get("technicalName")):
                        indice[nombre].add((f"inventario/{archivo.name}", tipo))
            except (OSError, ValueError, RecursionError):
                incidencias += 1
    return indice, incidencias


def estado_destino(nombre, esperado, indice):
    fuentes = indice.get(nombre, ())
    tipos = {tipo for _, tipo in fuentes if tipo}
    if not fuentes:
        estado = "sin_evidencia_local"
    elif len(tipos) > 1:
        estado = "tipos_en_conflicto"
    elif esperado and tipos and esperado not in tipos:
        estado = "tipo_no_coincide"
    elif not esperado or not tipos:
        estado = "nombre_encontrado_tipo_no_confirmado"
    else:
        estado = "tipo_coincide_en_evidencia_local"
    return {"estado": estado, "tipos_declarados": sorted(tipos)}


def evidencias_cadena(objeto, indice):
    tareas = []
    for nodo in lista(objeto.get("nodes")):
        if mapa(nodo).get("type") != "TASK":
            continue
        datos = mapa(nodo.get("taskIdentifier"))
        aplicacion = identificador(datos.get("applicationId"))
        nombre = identificador(datos.get("objectId"))
        estado = (estado_destino(nombre, APLICACIONES.get(aplicacion), indice) if nombre else
                  {"estado": "sin_nombre_de_destino"})
        tareas.append({"nodo": nodo.get("id") if type(nodo.get("id")) is int else None,
                       "aplicacion": aplicacion, "actividad": identificador(datos.get("activity")),
                       "destino": nombre, **estado})
    incidencias = [t for t in tareas if t["estado"] != "tipo_coincide_en_evidencia_local"]
    correctas = [t for t in tareas if t["estado"] == "tipo_coincide_en_evidencia_local"]
    return {"tareas": len(tareas), "tareas_con_comprobaciones_pendientes": muestra(incidencias),
            "muestra_tipos_coincidentes": correctas[:LIMITE]}


def origenes(consulta):
    consulta = mapa(consulta)
    referencia = lista(consulta.get("ref"))
    if referencia and (nombre := identificador(referencia[0]) or identificador(mapa(referencia[0]).get("id"))):
        yield nombre
    if "SELECT" in consulta:
        yield from origenes(mapa(consulta["SELECT"]).get("from"))
    if "SET" in consulta:
        for entrada in lista(mapa(consulta["SET"]).get("args")):
            yield from origenes(entrada)
    if "join" in consulta:
        for entrada in lista(consulta.get("args")):
            yield from origenes(entrada)


def evidencias_sql(objeto):
    query = mapa(objeto.get("query"))
    select = mapa(query.get("SELECT"))
    resumen = {"origenes_csn": muestra(sorted(set(origenes(query)))),
               "where_en_select": bool(select.get("where"))}
    if "SET" in query:
        resumen["filtro_select_csn"] = {"estado": "requiere_revision_por_rama"}
    else:
        resumen["filtro_select_csn"] = filtro_csn(select.get("where"))
    resumen["filtro_sql_editor"] = filtro_sql(objeto.get("@DataWarehouse.sqlEditor.query"))
    columnas = lista(select.get("columns"))
    nombres = []
    for columna in columnas:
        columna = mapa(columna)
        ref = lista(columna.get("ref"))
        nombre = identificador(columna.get("as")) or (identificador(ref[-1]) if ref else None)
        if not nombre or nombre == "*":
            break
        nombres.append(nombre)
    else:
        elementos = mapa(objeto.get("elements"))
        if columnas and elementos:
            faltan = sorted(set(nombres) - elementos.keys())
            sin_proyectar = sorted(elementos.keys() - set(nombres))
            if faltan or sin_proyectar or len(set(nombres)) != len(nombres):
                resumen["diferencias_select_vs_elements"] = {
                    "sin_definicion": muestra(faltan), "sin_proyeccion": muestra(sin_proyectar),
                    "nombres_repetidos": len(nombres) - len(set(nombres)),
                }
            else:
                resumen["nombres_select_y_elements_coinciden"] = True
    return resumen


def evidencias_replica(objeto, indice):
    contenido = mapa(objeto.get("contents"))
    tareas = []
    for tarea in lista(contenido.get("replicationTasks")):
        tarea = mapa(tarea)
        destino = identificador(mapa(tarea.get("targetObject")).get("name"))
        tareas.append({
            "origen_declarado": identificador(mapa(tarea.get("sourceObject")).get("name")),
            "destino_declarado": destino,
            "modo_de_carga": identificador(tarea.get("loadType")),
            "truncate": tarea["truncate"] if isinstance(tarea.get("truncate"), bool) else None,
            "estado_destino": estado_destino(destino, None, indice)["estado"] if destino else "sin_nombre",
        })
    sistemas = {}
    for clave in ("sourceSystem", "targetSystem"):
        modos = {modo for sistema in lista(contenido.get(clave))
                 if (modo := identificador(mapa(sistema).get("connectionType")))}
        sistemas[clave] = muestra(sorted(modos))
    return {"solo_lectura_declarado": objeto.get("@DataWarehouse.contentImport.readOnly") is True,
            "tipos_de_conexion": sistemas, "tareas_de_replica": muestra(tareas),
            "tareas_con_truncate": sum(t["truncate"] is True for t in tareas)}
