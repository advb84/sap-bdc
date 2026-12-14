"""Librería para generar vistas GRÁFICAS (Graphical View Builder) de SAP Datasphere: cualquier semántica y un grafo de nodos.

Patrón copiado de la estructura de vistas gráficas desplegadas (contenido SAP y objetos propios de prueba); ver csn/README.md.
Uso: desde el gen.py del desarrollo
    import sys, pathlib; sys.path.insert(0, r"<ruta a la carpeta referencias/csn del plugin>")
    from vista_grafica import build_view, save
    csn = build_view(cfg); save(csn, "MI_VISTA.json")

Semánticas (cfg["semantica"]):
  relacional -> DATA_STRUCTURE            (Output sin dataCategory)
  texto      -> LANGUAGE_DEPENDENT_TEXT   (TEXT)       necesita cfg["idioma"] y cfg["texto"]
  dimension  -> ANALYTICAL_DIMENSION      (DIMENSION)  opcional: asociaciones (texto / clave externa), jerarquía, textos
  fact       -> ANALYTICAL_FACT           (FACT)       necesita cfg["medidas"]; opcional: asociaciones a dimensiones

Dos formas de describir el flujo
--------------------------------
A) CADENA (un solo origen): Entity -> [Filter] -> Projection -> [Calculated Columns] -> Output
   origen: {"nombre", "csn"}            columnas: columnas del origen que pasan (None = todas)
   renombrar: {col: (nuevo, etiqueta)}  filtro: {"col", "op", "val"}       calculadas: [...]
B) GRAFO (joins, uniones, agregaciones, varios orígenes): cfg["nodos"] = lista en orden; la salida es el último nodo.
   {"id", "tipo": "origen",      "nombre", "csn"}                                   tabla remota del espacio
   {"id", "tipo": "filtro",      "entrada", "col", "op" ("="), "val"}  o  "cxn": [...] (where en CXN) + "condicion" (texto)
   {"id", "tipo": "proyeccion",  "entrada", "quitar": [cols], "renombrar": {col: (nuevo, etiqueta)}}
   {"id", "tipo": "calculadas",  "entrada", "columnas": [calc, ...]}
   {"id", "tipo": "join",        "izq", "der", "join": "left"|"inner"|"right"|"full", "on": [(col_izq, col_der), ...]}
   {"id", "tipo": "agregacion",  "entrada", "agregar": {col: "SUM"|"MIN"|"MAX"|"COUNT"|"AVG"}}   el resto agrupa
   {"id", "tipo": "union",       "entradas": [id, id, ...], "all": True}      columnas por nombre; si falta -> NULL
   - Después de un join, una columna repetida (p. ej. la clave del on) se nombra "COL#2" para quitarla o renombrarla.
   - calc = {"name", "label", "type", "length"|("precision","scale"), "expression" (texto del editor, nombres del nodo
     anterior), "cxn": {"xpr": [...]}|{"val": x}|{"func":..,"args":[..]}}; en el cxn, {"ref": ["COL"]} es una columna
     del nodo anterior y la librería la sustituye por su expresión real.

Resto de claves de cfg: nombre, label, semantica, expuesta, claves (columnas de salida; por defecto las del origen),
  idioma, texto, textos {clave: col_texto}, medidas, asociaciones, jerarquia (ver ejemplo_vistas_graficas_gen.py).
"""
import copy
import json
import pathlib
import uuid

PATRON = {
    "relacional": ("DATA_STRUCTURE", [{"#": "DATA_STRUCTURE"}], None),  # el editor no pone dataCategory en las relacionales
    "texto": ("LANGUAGE_DEPENDENT_TEXT", [{"#": "LANGUAGE_DEPENDENT_TEXT"}], "TEXT"),
    "dimension": ("ANALYTICAL_DIMENSION", [{"#": "ANALYTICAL_DIMENSION"}], "DIMENSION"),
    "fact": ("ANALYTICAL_FACT", [{"#": "ANALYTICAL_PROVIDER"}, {"#": "ANALYTICAL_FACT"}], "FACT"),
}
NATIVE = {"cds.String": "NVARCHAR", "cds.Decimal": "DECIMAL", "cds.Integer": "INTEGER", "cds.Date": "DATE",
          "cds.Integer64": "BIGINT", "cds.Double": "DOUBLE", "cds.Boolean": "BOOLEAN", "cds.Timestamp": "TIMESTAMP"}
FONT = 'bold 11px "72","72full",Arial,Helvetica,sans-serif'
UI_NODE = {  # tipo -> (classDefinition, nombre base, símbolo)
    "origen": ("Entity", None, "EntitySymbol"),
    "filtro": ("Filter", "Filter", "FilterSymbol"),
    "proyeccion": ("RenameElements", "Projection", "RenameSymbol"),
    "calculadas": ("CalculatedElements", "Calculated Columns", "CalculatedSymbol"),
    "join": ("Join", "Join", "JoinSymbol"),
    "agregacion": ("AggregatedElements", "Aggregation", "AggregationSymbol"),
    "union": ("Union", "Union", "UnionSymbol"),
}


def _uid():
    return str(uuid.uuid4())


def _tipo(col):
    """Propiedades de tipo para un Element del uiModel y para un element CSN."""
    t = col.get("type", "cds.String")
    ui = {"length": col.get("length") or 0, "precision": col.get("precision") or 0, "scale": col.get("scale") or 0}
    csn = {"type": t}
    if t == "cds.String":
        csn["length"] = col.get("length")
    elif t == "cds.Decimal":
        ui["dataType"] = t
        csn.update(precision=col.get("precision"), scale=col.get("scale"))
    else:
        ui["dataType"] = t
    return ui, csn


def _sustituir(expr, cols):
    """Sustituye {"ref": [NOMBRE]} por la expresión de la columna NOMBRE del nodo anterior (cols: nombre -> expr)."""
    if isinstance(expr, dict):
        if set(expr) == {"ref"} and len(expr["ref"]) == 1 and expr["ref"][0] in cols:
            return copy.deepcopy(cols[expr["ref"][0]])
        return {k: _sustituir(v, cols) for k, v in expr.items()}
    if isinstance(expr, list):
        return [_sustituir(x, cols) for x in expr]
    return expr


def _cadena_a_grafo(cfg):
    """Convierte la configuración en cadena (forma A) a nodos (forma B)."""
    org = cfg["origen"]
    src = json.loads(pathlib.Path(org["csn"]).read_text(encoding="utf-8-sig"))["definitions"][org["nombre"]]
    todas = [n for n, e in src["elements"].items() if e.get("type") != "cds.Association"]
    sel = cfg.get("columnas") or todas
    nodos = [{"id": "src", "tipo": "origen", "nombre": org["nombre"], "csn": org["csn"]}]
    if cfg.get("filtro"):
        nodos.append({"id": "fil", "tipo": "filtro", "entrada": nodos[-1]["id"], **cfg["filtro"]})
    nodos.append({"id": "prj", "tipo": "proyeccion", "entrada": nodos[-1]["id"],
                  "quitar": [c for c in todas if c not in sel], "renombrar": cfg.get("renombrar", {}), "orden": sel})
    if cfg.get("calculadas"):
        nodos.append({"id": "cal", "tipo": "calculadas", "entrada": "prj", "columnas": cfg["calculadas"]})
    return nodos


def _distribuir_diagrama(contenido, simbolos):
    """Coloca un flujo de una salida con un sucesor como máximo por símbolo."""
    nodos = {}
    enlaces = []
    for clave in simbolos:
        simbolo = contenido[clave]
        if simbolo["classDefinition"].endswith(".AssociationSymbol"):
            enlaces.append(simbolo)
        else:
            nodos[clave] = simbolo

    entradas = {clave: [] for clave in nodos}
    salientes = set()
    for enlace in enlaces:
        origen, destino = enlace["sourceSymbol"], enlace["targetSymbol"]
        if origen not in nodos or destino not in nodos or origen in salientes:
            raise ValueError("el diagrama requiere enlaces entre símbolos con un único sucesor")
        salientes.add(origen)
        entradas[destino].append(origen)
    salidas = nodos.keys() - salientes
    if len(salidas) != 1:
        raise ValueError("el diagrama requiere una única salida")
    salida = next(iter(salidas))

    for destino, origenes in entradas.items():
        principal = contenido.get(nodos[destino].get("object"), {}).get("leftInput")
        if principal is not None:
            origenes.sort(key=lambda origen: nodos[origen].get("object") != principal)

    medidas = {clave: (simbolo.get("width", 48), simbolo.get("height", 32))
               for clave, simbolo in nodos.items()}
    alto_fila = max(alto for _, alto in medidas.values()) + 34
    visitados = set()

    def colocar(clave, x):
        if clave in visitados:
            raise ValueError("el diagrama contiene un ciclo o una rama compartida")
        visitados.add(clave)
        ancho = medidas[clave][0]
        posiciones = {clave: (x, 0)}
        franjas = {0: [(x, x + ancho)]}
        distancia = max(56, 32 + 8 * len(entradas[clave]))
        for indice, origen in enumerate(entradas[clave]):
            rama, ocupadas = colocar(origen, x - distancia - medidas[origen][0])
            inicio_ruta = rama[origen][0] + medidas[origen][0]
            ocupadas[0].append((inicio_ruta, x))
            fila = 0 if indice == 0 else 1
            if indice:
                while any(
                    a < d and c < b
                    for nivel, intervalos in ocupadas.items()
                    for a, b in intervalos
                    for c, d in franjas.get(nivel + fila, ())
                ):
                    fila += 1
            posiciones.update({nodo: (px, nivel + fila)
                               for nodo, (px, nivel) in rama.items()})
            for nivel, intervalos in ocupadas.items():
                franjas.setdefault(nivel + fila, []).extend(intervalos)
        return posiciones, franjas

    posiciones, _ = colocar(salida, 0)
    if len(posiciones) != len(nodos):
        raise ValueError("el diagrama contiene símbolos desconectados de la salida")

    izquierda = min(x for x, _ in posiciones.values())
    centros = {}
    for clave, (x, fila) in posiciones.items():
        ancho, alto = medidas[clave]
        centro_y = 20 + fila * alto_fila
        x = x - izquierda - 420
        nodos[clave].update(x=x, y=centro_y - alto // 2)
        centros[clave] = (x, x + ancho, centro_y)

    orden_entradas = {destino: {origen: i for i, origen in enumerate(origenes)}
                      for destino, origenes in entradas.items()}
    for enlace in enlaces:
        origen, destino = enlace["sourceSymbol"], enlace["targetSymbol"]
        _, x1, y1 = centros[origen]
        x2, _, y2 = centros[destino]
        if y1 == y2:
            puntos = [(x1, y1), (x2, y2)]
        else:
            indice = orden_entradas[destino][origen]
            giro = x2 - 16 - indice * 8
            puerto = y2 + min(12, 4 + indice * 3)
            puntos = [(x1, y1), (giro, y1), (giro, puerto), (x2, puerto)]
        enlace["points"] = " ".join(f"{x},{y}" for x, y in puntos)


def reordenar_vista(csn, nombre):
    """Reubica los símbolos de una vista exportada sin modificar su lógica."""
    ajustes = csn["editorSettings"][nombre]
    modelo = json.loads(ajustes["uiModel"])
    contenido = modelo["contents"]
    diagramas = [objeto for objeto in contenido.values()
                 if objeto.get("classDefinition") == "sap.cdw.querybuilder.ui.Diagram"]
    if len(diagramas) != 1:
        raise ValueError("se requiere un único diagrama gráfico")
    _distribuir_diagrama(contenido, diagramas[0]["symbols"])
    ajustes["uiModel"] = json.dumps(modelo, ensure_ascii=False, separators=(",", ":"))


def build_view(cfg):
    sem = cfg["semantica"]
    pattern, caps, data_cat = PATRON[sem]
    vista, expuesta = cfg["nombre"], cfg.get("expuesta", False)
    nodos = cfg.get("nodos") or _cadena_a_grafo(cfg)
    contents = {}

    def element(name, label, idx, col, new_name=None, **extra):
        ui_t, _ = _tipo(col)
        e = {"classDefinition": "sap.cdw.querybuilder.Element", "name": name, "label": label,
             "newName": new_name or name, "indexOrder": idx}
        e.update(ui_t)
        e.update({k: v for k, v in extra.items() if v is not None})
        i = _uid()
        contents[i] = e
        return i

    # ------------------------------------------------------------------ 1) columnas y estado CXN por nodo
    # col = {"uid", "orig" (name en el uiModel), "name" (nombre actual), "label", "type", ..., "key", "removed"}
    # estado = {"from", "cols": {name: expr}, "where", "bare" (entidad sin tocar), "alias"}
    N, ST, COLS, NAMES = {}, {}, {}, {}
    cuenta = {}
    corto_ok = False
    for nd in nodos:
        t = nd["tipo"]
        N[nd["id"]] = nd
        if t != "origen":
            base = UI_NODE[t][1]
            cuenta[base] = cuenta.get(base, 0) + 1
            NAMES[nd["id"]] = nd.get("titulo") or f"{base} {cuenta[base]}"
        if t == "origen":
            sdef = json.loads(pathlib.Path(nd["csn"]).read_text(encoding="utf-8-sig"))["definitions"][nd["nombre"]]
            nd["_def"] = sdef
            NAMES[nd["id"]] = nd["nombre"]
            cols = [dict(e, uid=_uid(), orig=n, name=n, label=e.get("@EndUserText.label", n), key=bool(e.get("key")))
                    for n, e in sdef["elements"].items() if e.get("type") != "cds.Association"]
            COLS[nd["id"]] = cols
            ST[nd["id"]] = {"from": {"ref": [nd["nombre"]]}, "cols": {c["name"]: {"ref": [nd["nombre"], c["name"]]} for c in cols},
                            "where": None, "bare": True}
        elif t == "filtro":
            inp = ST[nd["entrada"]]
            st = dict(inp, bare=False, cols=dict(inp["cols"]))
            cond = nd.get("cxn") or [{"ref": [nd["col"]]}, nd.get("op", "="), {"val": nd["val"]}]
            cond = _sustituir(cond, inp["cols"])
            if inp.get("groupBy"):
                st = _wrap(inp, NAMES[nd["entrada"]], COLS[nd["entrada"]])
            st["where"] = (st["where"] + ["and"] + cond) if st.get("where") else cond
            COLS[nd["id"]] = [dict(c) for c in COLS[nd["entrada"]] if not c.get("removed")]
            v = nd.get("val")
            nd["_condicion"] = nd.get("condicion") or f"{nd['col']} {nd.get('op', '=')} " + (f"'{v}'" if isinstance(v, str) else str(v))
            ST[nd["id"]] = st
        elif t == "proyeccion":
            inp = ST[nd["entrada"]]
            quitar = set(nd.get("quitar", []))
            ren = nd.get("renombrar", {})
            cols, newcols = [], {}
            for c in COLS[nd["entrada"]]:
                if c.get("removed"):
                    continue
                c2 = dict(c)
                if c["name"] in quitar:
                    c2["removed"] = True
                elif c["name"] in ren:
                    c2["name"], lab = ren[c["name"]]
                    c2["label"] = lab or c["label"]
                if not c2.get("removed"):
                    newcols[c2["name"]] = inp["cols"][c["name"]]
                cols.append(c2)
            if nd.get("orden"):  # orden de salida explícito (forma cadena)
                pos = {n: i for i, n in enumerate(nd["orden"])}
                cols.sort(key=lambda c: (c.get("removed", False), pos.get(c["orig"], 999)))
            COLS[nd["id"]] = cols
            ST[nd["id"]] = dict(inp, cols=newcols, bare=inp["bare"] and not quitar and not ren)
        elif t == "calculadas":
            inp = ST[nd["entrada"]]
            cols = [dict(c) for c in COLS[nd["entrada"]] if not c.get("removed")]
            newcols = dict(inp["cols"])
            nd["_new"] = set()
            for k in nd["columnas"]:
                u = _uid()
                nd["_new"].add(u)
                cols.append(dict(k, uid=u, orig=k["name"], name=k["name"], label=k["label"], key=False, calc=True))
                newcols[k["name"]] = _sustituir(k["cxn"], inp["cols"])
            COLS[nd["id"]] = cols
            ST[nd["id"]] = dict(inp, cols=newcols, bare=False)
        elif t == "join":
            l_id, r_id = nd["izq"], nd["der"]
            sides = []
            for sid in (l_id, r_id):
                s = ST[sid]
                if s["bare"] and not s.get("groupBy"):
                    ent = s["from"]["ref"][0]
                    sides.append((s["from"], {n: {"ref": [ent, n]} for n in s["cols"]}))
                else:
                    w = _wrap(s, NAMES[sid], COLS[sid])
                    sides.append((w["from"], w["cols"]))
            lcols = [dict(c) for c in COLS[l_id] if not c.get("removed")]
            rcols = [dict(c) for c in COLS[r_id] if not c.get("removed")]
            cols, exprs, vistos = [], {}, set()
            for side, lista in ((0, lcols), (1, rcols)):
                for c in lista:
                    nm = c["name"]
                    alias = nm if nm not in vistos else f"{nm}#2"
                    exprs[alias] = sides[side][1][nm]
                    vistos.add(nm)
                    cols.append(dict(c, name=alias, _join_name=nm, _side=side))
            on = []
            for i, (a, b) in enumerate(nd["on"]):
                if i:
                    on.append("and")
                on += [sides[0][1][a], "=", sides[1][1][b]]
            COLS[nd["id"]] = cols
            ST[nd["id"]] = {"from": {"join": nd.get("join", "left"), "args": [sides[0][0], sides[1][0]], "on": on},
                            "cols": exprs, "where": None, "bare": False}
        elif t == "agregacion":
            inp = ST[nd["entrada"]]
            alias = NAMES[nd["id"]]
            agg = nd["agregar"]
            cols = [dict(c) for c in COLS[nd["entrada"]] if not c.get("removed")]
            inner_cols, group = [], []
            for c in cols:
                e = inp["cols"][c["name"]]
                if c["name"] in agg:
                    inner_cols.append({"as": c["name"], "func": agg[c["name"]], "args": [e]})
                    c["agg"] = agg[c["name"]]
                else:
                    inner_cols.append({"as": c["name"], **copy.deepcopy(e)})
                    group.append(copy.deepcopy(e))
                    if c["key"]:
                        inner_cols[-1]["key"] = True
            sel = {"from": inp["from"], "columns": inner_cols}
            if inp.get("where"):
                sel["where"] = inp["where"]
            sel["groupBy"] = group
            COLS[nd["id"]] = cols
            ST[nd["id"]] = {"from": {"SELECT": sel, "as": alias}, "cols": {c["name"]: {"ref": [alias, c["name"]]} for c in cols},
                            "where": None, "bare": False}
        elif t == "union":
            alias = NAMES[nd["id"]]
            nombres, proto = [], {}
            for sid in nd["entradas"]:
                for c in COLS[sid]:
                    if not c.get("removed") and c["name"] not in proto:
                        nombres.append(c["name"])
                        proto[c["name"]] = c
            args = []
            for sid in nd["entradas"]:
                s = ST[sid]
                disp = {c["name"] for c in COLS[sid] if not c.get("removed")}
                ccols = []
                for n in nombres:
                    if n in disp:
                        e = s["cols"][n]
                        plain = "ref" in e and e["ref"][-1] == n and len(e) == 1
                        ccols.append(copy.deepcopy(e) if plain else {"as": n, **copy.deepcopy(e)})
                    else:
                        ccols.append({"val": None, "as": n})
                sel = {"from": s["from"], "columns": ccols}
                if s.get("where"):
                    sel["where"] = s["where"]
                args.append({"SELECT": sel})
            for sid in nd["entradas"]:  # en textos, la longitud de la unión es la mayor de las ramas
                for c in COLS[sid]:
                    p = proto.get(c["name"])
                    if p is not None and not c.get("removed") and (c.get("length") or 0) > (p.get("length") or 0):
                        proto[c["name"]] = dict(p, length=c["length"])
            cols = [dict(proto[n], uid=_uid(), orig=n, name=n, key=False) for n in nombres]
            COLS[nd["id"]] = cols
            ST[nd["id"]] = {"from": {"SET": {"op": "union", "all": nd.get("all", True), "args": args}, "as": alias},
                            "cols": {n: {"ref": [alias, n]} for n in nombres}, "where": None, "bare": False}
            nd["_proto"] = proto
        else:
            raise ValueError(f"tipo de nodo desconocido: {t}")

    last = nodos[-1]["id"]
    out_cols = [c for c in COLS[last] if not c.get("removed")]
    out_names = [c["name"] for c in out_cols]
    assert all("#" not in n for n in out_names), f"columnas repetidas tras un join sin quitar/renombrar: {out_names}"
    final = ST[last]
    if final.get("groupBy"):
        final = _wrap(final, NAMES[last], COLS[last])

    # ------------------------------------------------------------------ 2) semántica de salida
    origenes = [nd for nd in nodos if nd["tipo"] == "origen"]
    if "claves" in cfg:
        claves = set(cfg["claves"])
    else:
        claves = {c["name"] for c in out_cols if c.get("key") and not c.get("calc")}
    asocs = cfg.get("asociaciones", [])
    jer = cfg.get("jerarquia")
    medidas = set(cfg.get("medidas", []))
    textos = dict(cfg.get("textos") or {})
    if sem == "texto" and cfg.get("texto") and "textos" not in cfg:
        textos = {k: cfg["texto"] for k in claves if k != cfg.get("idioma")}
    fk_of, ft_of = {}, {}
    for a in asocs:
        col = a.get("columna_fk") or a["on"][0][0]
        (ft_of if a["tipo"] == "texto" else fk_of)[col] = a["name"]

    def sem_props(oname):
        p = {}
        if oname in claves:
            p["isKey"] = True
        if sem == "dimension":
            p["isDimension"] = True
        if sem == "texto":
            if oname == cfg.get("idioma"):
                p["semanticType"] = "@Semantics.language"
            elif oname == cfg.get("texto"):
                p["semanticType"] = "@Semantics.text"
        elif oname in textos.values():  # texto dentro de la propia vista (p. ej. dimensión con join a textos)
            p["semanticType"] = "@Semantics.text"
        if oname in fk_of:
            p["foreignKey"] = fk_of[oname]
        if oname in ft_of:
            p["foreignText"] = ft_of[oname]
        if oname in medidas:
            p.update(defaultAggregation="SUM", isMeasure=True)
        if oname in claves:
            p["isNotNull"] = True
        return p

    # ------------------------------------------------------------------ 3) uiModel: elementos por nodo (de la salida hacia atrás)
    ids = {"model": _uid(), "out": _uid(), "dia": _uid()}
    NID = {nd["id"]: _uid() for nd in nodos}
    succ_node = {}
    for nd in nodos:
        for k in ("entrada", "izq", "der"):
            if nd.get(k):
                succ_node[nd[k]] = nd["id"]
        for k in nd.get("entradas", []):
            succ_node[k] = nd["id"]
    EL = {}  # (node_id, uid) -> element id ;  para unión/salida por nombre
    out_el = {}
    for i, c in enumerate(out_cols):
        out_el[c["name"]] = element(c["orig"], c["label"], i, c, c["name"], expression="" if c.get("calc") else None,
                                    isCalculated=True, **sem_props(c["name"]))
    by_name_target = {last: out_el}  # nodo -> {nombre: element id} del nodo SIGUIENTE (para enlazar por nombre)

    def target_for(nid, c):
        nxt = succ_node.get(nid)
        if nxt is None:  # último nodo -> salida
            return None if c.get("removed") else out_el.get(c["name"])
        if c.get("removed"):
            return None
        tn = N[nxt]["tipo"]
        if tn == "union":
            return EL[(nxt, "name:" + c["name"])]
        if tn == "join":
            return EL[(nxt, c["uid"])]
        return EL.get((nxt, c["uid"]))

    for nd in reversed(nodos):
        nid, t = nd["id"], nd["tipo"]
        cols = COLS[nid]
        for i, c in enumerate(cols):
            col_t = c
            nat = NATIVE.get(c.get("type", "cds.String"))
            tgt = target_for(nid, c)
            extra = {"successorElement": tgt}
            if t == "origen":
                extra.update(nativeDataType=nat, isKey=True if c["key"] else None, isNotNull=True if c["key"] else None)
            elif t in ("filtro", "join"):
                extra.update(nativeDataType=nat, isKey=True if c["key"] else None, isNotNull=True if c["key"] else None)
            elif t == "proyeccion":
                extra.update(nativeDataType=nat, isRemoved=True if c.get("removed") else None)
                if c.get("removed"):
                    extra["successorElement"] = None
            elif t == "calculadas":
                nuevo = c["uid"] in nd["_new"]
                extra.update(expression=c["expression"] if nuevo else c["name"].split("#")[0], isCalculated=True,
                             nativeDataType=None if c.get("calc") else nat)
            elif t == "agregacion":
                extra.update(expression=c["name"], isCalculated=True, nativeDataType=nat,
                             defaultAggregation=c.get("agg"), isAggregated=True if c.get("agg") else None,
                             isKey=True if c["key"] else None, isNotNull=True if c["key"] else None)
            elif t == "union":
                extra.update(expression=f'"{c["name"]}"', isCalculated=True)
            new_name = c["name"].split("#")[0]
            orig = c["orig"]
            eid = element(orig, c["label"], i, col_t, new_name, **extra)
            EL[(nid, c["uid"])] = eid
            if t == "union":
                EL[(nid, "name:" + c["name"])] = eid
        if t == "calculadas":
            pass

    # nodos
    model_nodes = {ids["out"]: {"name": vista}}
    for nd in nodos:
        nid, t = nd["id"], nd["tipo"]
        model_nodes[NID[nid]] = {"name": NAMES[nid]}
        els = {EL[(nid, c["uid"])]: {"name": c["orig"]} for c in COLS[nid]}
        nxt = succ_node.get(nid)
        sn = NID[nxt] if nxt else ids["out"]
        if t == "origen":
            sdef = nd["_def"]
            o = {"classDefinition": "sap.cdw.querybuilder.Entity", "name": nd["nombre"], "label": sdef.get("@EndUserText.label", nd["nombre"])}
            if sdef.get("@DataWarehouse.remote.connection"):
                o["remote"] = {"connection": sdef["@DataWarehouse.remote.connection"], "table": sdef["@DataWarehouse.remote.entity"]}
            o.update({"isPinToMemoryEnabled": False, "isAllowConsumption": False, "isHiddenInUi": False, "#objectStatus": "1",
                      "elements": els, "successorNode": sn})
        elif t == "filtro":
            o = {"classDefinition": "sap.cdw.querybuilder.Filter", "condition": nd["_condicion"], "name": NAMES[nid],
                 "elements": els, "successorNode": sn}
        elif t == "proyeccion":
            o = {"classDefinition": "sap.cdw.querybuilder.RenameElements", "_isProjectionNode": False, "name": NAMES[nid],
                 "elements": els, "successorNode": sn}
        elif t == "calculadas":
            o = {"classDefinition": "sap.cdw.querybuilder.CalculatedElements", "name": NAMES[nid], "elements": els, "successorNode": sn}
        elif t == "join":
            maps = {}
            for a, b in nd["on"]:
                la = next(c for c in COLS[nd["izq"]] if c["name"] == a and not c.get("removed"))
                rb = next(c for c in COLS[nd["der"]] if c["name"] == b and not c.get("removed"))
                m = _uid()
                contents[m] = {"classDefinition": "sap.cdw.commonmodel.ElementMapping",
                               "source": EL[(nd["izq"], la["uid"])], "target": EL[(nd["der"], rb["uid"])]}
                maps[m] = {}
            o = {"classDefinition": "sap.cdw.querybuilder.Join", "type": nd.get("join", "left"), "name": NAMES[nid], "mappings": maps,
                 "leftInput": NID[nd["izq"]], "rightInput": NID[nd["der"]], "elements": els, "successorNode": sn}
        elif t == "agregacion":
            o = {"classDefinition": "sap.cdw.querybuilder.AggregatedElements", "condition": "", "name": NAMES[nid],
                 "elements": els, "successorNode": sn}
        elif t == "union":
            o = {"classDefinition": "sap.cdw.querybuilder.Union", "isUnionAll": nd.get("all", True), "name": NAMES[nid],
                 "elements": els, "successorNode": sn}
        contents[NID[nid]] = o

    # asociaciones
    model_assocs, out_assocs = {}, {}
    for a in asocs:
        d = a["destino"]
        dn_id, as_id = _uid(), _uid()
        dn_el = {}
        for i, col in enumerate(d["columnas"]):
            extra = {"isKey": True, "isNotNull": True} if col.get("key") else {}
            dn_el[col["name"]] = element(col["name"], col.get("label", col["name"]), i, col, **extra)
        contents[dn_id] = {
            "classDefinition": "sap.cdw.querybuilder.DimensionNode", "name": d["nombre"], "label": d.get("label", d["nombre"]),
            "type": "View (Text)" if d["dataCategory"] == "TEXT" else "View (Dimension)",
            "isPinToMemoryEnabled": False, "dataCategory": d["dataCategory"], "isAllowConsumption": False,
            "#objectStatus": "1", "elements": {i: {"name": n} for n, i in dn_el.items()}}
        maps = {}
        for so, de in a["on"]:
            m = _uid()
            contents[m] = {"classDefinition": "sap.cdw.commonmodel.ElementMapping", "source": out_el[so], "target": dn_el[de]}
            maps[m] = {}
        contents[as_id] = {"classDefinition": "sap.cdw.querybuilder.Association", "name": a["name"], "label": a["label"],
                           "source": ids["out"], "target": dn_id, "mappings": maps}
        model_assocs[as_id] = {"name": a["name"]}
        if a["tipo"] != "texto":
            out_assocs[as_id] = {"name": a["name"]}
        model_nodes[dn_id] = {"name": d["nombre"]}
    for clave, txt in textos.items():
        contents[out_el[clave]]["labelElement"] = out_el[txt]
    out_hier = {}
    if jer:
        h = _uid()
        contents[h] = {"classDefinition": "sap.cdw.commonmodel.ParentChildHierarchy", "name": jer["name"], "label": jer["label"],
                       "parentElement": {out_el[jer["padre"]]: {"name": jer["padre"]}},
                       "childElement": {out_el[jer["hijo"]]: {"name": jer["hijo"]}}}
        out_hier[h] = {"name": jer["name"]}

    model = {"classDefinition": "sap.cdw.querybuilder.Model", "name": vista, "label": cfg["label"],
             "modificationDate": 0, "deploymentDate": 0, "#objectStatus": "0", "output": ids["out"], "nodes": model_nodes}
    if model_assocs:
        model["associations"] = model_assocs
    model["diagrams"] = {ids["dia"]: {}}
    contents[ids["model"]] = model
    out = {"classDefinition": "sap.cdw.querybuilder.Output", "name": vista, "type": "graphicView", "isPinToMemoryEnabled": False,
           **({"dataCategory": data_cat} if data_cat else {}), "isAllowConsumption": expuesta,
           "modificationDate": 0, "deploymentDate": 0, "#objectStatus": "0",
           "elements": {out_el[c["name"]]: {"name": c["orig"]} for c in out_cols}}
    if out_assocs:
        out["associations"] = out_assocs
    if out_hier:
        out["hierarchies"] = out_hier
    contents[ids["out"]] = out

    # ------------------------------------------------------------------ 4) diagrama
    sym = {}
    for nd in nodos:
        nid, t = nd["id"], nd["tipo"]
        cls = UI_NODE[t][2]
        simbolo = {"classDefinition": f"sap.cdw.querybuilder.ui.{cls}", "object": NID[nid]}
        if t == "origen":
            n = sum(1 for v in sym.values() if v["classDefinition"].endswith("EntitySymbol")) + 1
            simbolo.update(name=f"Entity Symbol {n}", width=160, height=40, displayName=f"Entity Symbol {n}")
        elif t in ("filtro", "join", "union", "agregacion"):
            simbolo["font"] = FONT
        sym[_uid()] = simbolo
    sym_out = _uid()
    sym[sym_out] = {"classDefinition": "sap.cdw.querybuilder.ui.OutputSymbol", "width": 140,
                    "height": 40, "object": ids["out"]}
    sym_of = {v["object"]: k for k, v in sym.items()}
    symbols = {}
    for sid, simbolo in sym.items():
        contents[sid] = simbolo
        symbols[sid] = {"name": simbolo["name"]} if "name" in simbolo else {}
    for nd in nodos:
        nid = nd["id"]
        nxt = succ_node.get(nid)
        aid = _uid()
        contents[aid] = {"classDefinition": "sap.cdw.querybuilder.ui.AssociationSymbol",
                         "contentOffsetX": 5, "contentOffsetY": 5,
                         "sourceSymbol": sym_of[NID[nid]], "targetSymbol": sym_of[NID[nxt]] if nxt else sym_out}
        symbols[aid] = {}
    contents[ids["dia"]] = {"classDefinition": "sap.cdw.querybuilder.ui.Diagram", "symbols": symbols}
    _distribuir_diagrama(contents, symbols)

    # ------------------------------------------------------------------ 5) CSN
    corto = bool(asocs) and len(origenes) == 1 and isinstance(final["from"], dict) and "ref" in final["from"]
    ent0 = origenes[0]["nombre"]

    def acortar(x):
        if not corto:
            return x
        if isinstance(x, dict):
            if set(x) >= {"ref"} and len(x["ref"]) == 2 and x["ref"][0] == ent0:
                return dict(x, ref=[x["ref"][1]])
            return {k: acortar(v) for k, v in x.items()}
        if isinstance(x, list):
            return [acortar(v) for v in x]
        return x

    elements, columns = {}, []
    for c in out_cols:
        on = c["name"]
        _, tcsn = _tipo(c)
        el = {"@EndUserText.label": c["label"], **tcsn}
        if on in claves:
            el.update(key=True, notNull=True)
        if sem == "dimension":
            el["@Analytics.dimension"] = True
        if sem == "texto" and on == cfg.get("idioma"):
            el["@Semantics.language"] = True
        if (sem == "texto" and on == cfg.get("texto")) or (sem != "texto" and on in textos.values()):
            el["@Semantics.text"] = True
        if on in textos:
            el["@ObjectModel.text.element"] = [{"=": textos[on]}]
        if on in ft_of:
            el["@ObjectModel.text.association"] = {"=": ft_of[on]}
        if on in fk_of:
            el["@ObjectModel.foreignKey.association"] = {"=": fk_of[on]}
        if on in medidas:
            el["@AnalyticsDetails.measureType"] = {"#": "BASE"}
            el["@Aggregation.default"] = {"#": "SUM"}
        elements[on] = el
        e = acortar(copy.deepcopy(final["cols"][on]))
        plain_same = corto and set(e) == {"ref"} and e["ref"][-1] == on
        col = dict(e) if plain_same else {"as": on, **e}
        if on in claves:
            col["key"] = True
        columns.append(col)
    mixin = {}
    for a in asocs:
        tgt = a["destino"]["nombre"]

        def on_expr(prefix):
            ex = []
            for i, (so, de) in enumerate(a["on"]):
                if i:
                    ex.append("and")
                ex += [{"ref": prefix + [so]}, "=", {"ref": [a["name"], de]}]
            return ex
        elements[a["name"]] = {"type": "cds.Association", "@EndUserText.label": a["label"], "on": on_expr([]), "target": tgt}
        mixin[a["name"]] = {"type": "cds.Association", "@EndUserText.label": a["label"], "on": on_expr(["$projection"]), "target": tgt}
        columns.append({"ref": [a["name"]]})
    select = {"from": final["from"], "columns": columns}
    if mixin:
        select["mixin"] = mixin
    if final.get("where"):
        select["where"] = acortar(final["where"])
    d = {"kind": "entity", "elements": elements, "query": {"SELECT": select},
         "@EndUserText.label": cfg["label"], "@ObjectModel.modelingPattern": {"#": pattern},
         "@ObjectModel.supportedCapabilities": caps, "@DataWarehouse.consumption.external": expuesta}
    if jer:
        d["@Hierarchy.parentChild"] = [{"name": jer["name"], "label": jer["label"],
                                        "recurse": {"parent": [{"=": jer["padre"]}], "child": [{"=": jer["hijo"]}]}}]
    csn = {"definitions": {vista: d},
           "editorSettings": {vista: {"editor": {"lastModifier": "GRAPHICALVIEWBUILDER", "default": "GRAPHICALVIEWBUILDER"},
                                      "uiModel": json.dumps({"contents": contents}, ensure_ascii=False, separators=(",", ":"))}}}
    _check(csn, vista)
    return csn


def _wrap(st, alias, cols):
    """Envuelve un estado como subconsulta {SELECT..., as: alias} y devuelve el estado nuevo que la referencia."""
    names = [c["name"] for c in cols if not c.get("removed")]
    ccols = []
    for n in names:
        e = st["cols"][n]
        plain = set(e) == {"ref"} and e["ref"][-1] == n
        ccols.append(copy.deepcopy(e) if plain else {"as": n, **copy.deepcopy(e)})
    sel = {"from": st["from"], "columns": ccols}
    if st.get("where"):
        sel["where"] = st["where"]
    return {"from": {"SELECT": sel, "as": alias}, "cols": {n: {"ref": [alias, n]} for n in names}, "where": None, "bare": False}


def _check(csn, vista):
    ui = json.loads(csn["editorSettings"][vista]["uiModel"])["contents"]
    for i, e in ui.items():
        for r in ("successorNode", "successorElement", "object", "sourceSymbol", "targetSymbol", "output", "source", "target",
                  "leftInput", "rightInput", "labelElement"):
            if r in e and isinstance(e[r], str):
                assert e[r] in ui, f"{e['classDefinition']}.{r} -> {e[r]} no existe"
        for coll in ("elements", "nodes", "associations", "hierarchies", "mappings", "symbols", "parentElement", "childElement"):
            for k in (e.get(coll) or {}):
                assert k in ui, f"{e['classDefinition']}.{coll} -> {k} no existe"
    d = csn["definitions"][vista]
    cols = {c.get("as") or c["ref"][-1] for c in d["query"]["SELECT"]["columns"]}
    assert set(d["elements"]) == cols, f"elements {set(d['elements'])} != columns {cols}"


def save(csn, path):
    p = pathlib.Path(path)
    p.write_text(json.dumps(csn, ensure_ascii=False, indent=2), encoding="utf-8")
    v = next(iter(csn["definitions"]))
    ui = json.loads(csn["editorSettings"][v]["uiModel"])["contents"]
    print(f"OK {p.name}: {len(csn['definitions'][v]['elements'])} elementos, {len(ui)} objetos en uiModel")


def _main():
    import argparse

    parser = argparse.ArgumentParser(description="Reordena el diagrama de una vista gráfica exportada.")
    parser.add_argument("origen", type=pathlib.Path)
    parser.add_argument("destino", type=pathlib.Path, help="fichero nuevo con el mismo nombre")
    args = parser.parse_args()
    if args.origen.name != args.destino.name or args.origen.suffix.lower() != ".json":
        parser.error("origen y destino deben ser ficheros .json con el mismo nombre")
    try:
        csn = json.loads(args.origen.read_text(encoding="utf-8-sig"))
        reordenar_vista(csn, args.origen.stem)
        with args.destino.open("x", encoding="utf-8") as salida:
            json.dump(csn, salida, ensure_ascii=False, indent=2)
            salida.write("\n")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(args.destino)


if __name__ == "__main__":
    _main()
