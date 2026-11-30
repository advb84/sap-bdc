"""Genera una vista GRÁFICA (Graphical View Builder) de ejemplo.

Cadena de nodos: Entity (origen) -> Filter -> Projection (RenameElements) -> Calculated Columns -> Output
Patrón copiado de vistas gráficas reales exportadas de un tenant (con `read`):
  - definitions.<VISTA>: CSN normal (elements + query.SELECT en CXN, plano: from.ref + columns + where)
  - editorSettings.<VISTA>.editor.default = GRAPHICALVIEWBUILDER
  - editorSettings.<VISTA>.uiModel = JSON *en texto* con nodos, elementos encadenados y símbolos del diagrama

Uso: python -I gen.py  -> escribe <VISTA>.json junto a este script.
"""
import json
import pathlib
import uuid

HERE = pathlib.Path(__file__).parent

# ---------------- Configuración del ejemplo ----------------
VISTA = "2VR_FI_SOCIEDAD_GRAFICA"
LABEL = "Sociedad (ejemplo vista gráfica)"
ORIGEN = "0COMP_CODE_ATTR"                     # tabla remota del espacio
ORIGEN_CSN = HERE / "ref" / f"{ORIGEN}.json"   # exportado con `read`
EXPUESTA = True                                # Expose for Consumption

FILTRO_COL, FILTRO_VAL = "LAND1", "ES"          # nodo Filter
QUITAR = {"KKBER", "RCOMP"}                     # columnas que la proyección elimina
RENOMBRAR = {"WAERS": ("MONEDA", "Moneda")}     # col origen -> (nombre nuevo, etiqueta)
CALCULADA = {                                   # nodo Calculated Columns
    "name": "SOCIEDAD_PAIS",
    "label": "Sociedad - País",
    "length": 8,
    "expression": "BUKRS || '-' || LAND1",      # en el uiModel (usa nombres del nodo anterior)
    "xpr": [{"ref": [ORIGEN, "BUKRS"]}, "||", {"val": "-"}, "||", {"ref": [ORIGEN, "LAND1"]}],  # en CXN
}

# ---------------- Origen ----------------
src = json.loads(ORIGEN_CSN.read_text(encoding="utf-8-sig"))
src_def = src["definitions"][ORIGEN]
src_cols = list(src_def["elements"].items())
remote = {
    "connection": src_def.get("@DataWarehouse.remote.connection"),
    "table": src_def.get("@DataWarehouse.remote.entity"),
}


def uid():
    return str(uuid.uuid4())


contents = {}


def element(name, label, idx, length, new_name=None, **extra):
    e = {
        "classDefinition": "sap.cdw.querybuilder.Element",
        "name": name,
        "label": label,
        "newName": new_name or name,
        "indexOrder": idx,
        "length": length,
        "precision": 0,
        "scale": 0,
    }
    e.update(extra)
    i = uid()
    contents[i] = e
    return i


# ---------------- Nodos (ids) ----------------
id_model, id_out, id_ent, id_fil, id_prj, id_cal, id_dia = (uid() for _ in range(7))

# Columnas por nodo: lista de (nombre_original, etiqueta, longitud, nombre_nuevo)
cols_src = [(n, e.get("@EndUserText.label", n), e.get("length", 0), n) for n, e in src_cols]
cols_prj = [(n, (RENOMBRAR[n][1] if n in RENOMBRAR else l), ln, (RENOMBRAR[n][0] if n in RENOMBRAR else n))
            for n, l, ln, _ in cols_src if n not in QUITAR]

# Elementos de cada nodo (de atrás hacia delante para poder enlazar successorElement)
out_ids, cal_ids = {}, {}
for idx, (n, l, ln, nn) in enumerate(cols_prj):
    extra = {"isCalculated": True}
    if src_def["elements"][n].get("key"):
        extra.update(isKey=True, isNotNull=True)
    out_ids[n] = element(n, l, idx, ln, nn, **extra)
calc_out_id = element(CALCULADA["name"], CALCULADA["label"], len(cols_prj), CALCULADA["length"],
                      expression="", isCalculated=True)

for idx, (n, l, ln, nn) in enumerate(cols_prj):
    cal_ids[n] = element(n, l, idx, ln, nn, expression=nn, isCalculated=True,
                         nativeDataType="NVARCHAR", successorElement=out_ids[n])
calc_cal_id = element(CALCULADA["name"], CALCULADA["label"], len(cols_prj), CALCULADA["length"],
                      expression=CALCULADA["expression"], isCalculated=True, successorElement=calc_out_id)

prj_ids = {}
for idx, (n, l, ln, nn) in enumerate(cols_prj):
    prj_ids[n] = element(n, l, idx, ln, nn, nativeDataType="NVARCHAR", successorElement=cal_ids[n])

fil_ids = {}
for idx, (n, l, ln, _) in enumerate(cols_src):
    extra = {"nativeDataType": "NVARCHAR"}
    if n in prj_ids:
        extra["successorElement"] = prj_ids[n]
    fil_ids[n] = element(n, l, idx, ln, **extra)

ent_ids = {}
for idx, (n, l, ln, _) in enumerate(cols_src):
    ent_ids[n] = element(n, l, idx, ln, nativeDataType="NVARCHAR", successorElement=fil_ids[n])


def emap(ids, names=None):
    return {i: {"name": n} for n, i in ids.items()}


contents[id_model] = {
    "classDefinition": "sap.cdw.querybuilder.Model",
    "name": VISTA, "label": LABEL,
    "modificationDate": 0, "deploymentDate": 0, "#objectStatus": "0",
    "output": id_out,
    "nodes": {id_out: {"name": VISTA}, id_ent: {"name": ORIGEN}, id_fil: {"name": "Filter 1"},
              id_prj: {"name": "Projection 1"}, id_cal: {"name": "Calculated Columns 1"}},
    "diagrams": {id_dia: {}},
}
contents[id_out] = {
    "classDefinition": "sap.cdw.querybuilder.Output", "name": VISTA, "type": "graphicView",
    "isPinToMemoryEnabled": False, "isAllowConsumption": EXPUESTA,
    "modificationDate": 0, "deploymentDate": 0, "#objectStatus": "0",
    "elements": {**emap(out_ids), calc_out_id: {"name": CALCULADA["name"]}},
}
contents[id_ent] = {
    "classDefinition": "sap.cdw.querybuilder.Entity", "name": ORIGEN,
    "label": src_def.get("@EndUserText.label", ORIGEN), "remote": remote,
    "isPinToMemoryEnabled": False, "isAllowConsumption": False, "isHiddenInUi": False,
    "#objectStatus": "1", "elements": emap(ent_ids), "successorNode": id_fil,
}
contents[id_fil] = {
    "classDefinition": "sap.cdw.querybuilder.Filter", "condition": f"{FILTRO_COL} = '{FILTRO_VAL}'",
    "name": "Filter 1", "elements": emap(fil_ids), "successorNode": id_prj,
}
contents[id_prj] = {
    "classDefinition": "sap.cdw.querybuilder.RenameElements", "_isProjectionNode": False,
    "name": "Projection 1", "elements": emap(prj_ids), "successorNode": id_cal,
}
contents[id_cal] = {
    "classDefinition": "sap.cdw.querybuilder.CalculatedElements", "name": "Calculated Columns 1",
    "elements": {**emap(cal_ids), calc_cal_id: {"name": CALCULADA["name"]}}, "successorNode": id_out,
}

# ---------------- Diagrama (símbolos y flechas) ----------------
FONT = 'bold 11px "72","72full",Arial,Helvetica,sans-serif'
y = -20
chain = [  # (id símbolo, definición)
    (uid(), {"classDefinition": "sap.cdw.querybuilder.ui.EntitySymbol", "name": "Entity Symbol 1",
             "x": -420, "y": y, "width": 160, "height": 40, "displayName": "Entity Symbol 1", "object": id_ent}),
    (uid(), {"classDefinition": "sap.cdw.querybuilder.ui.FilterSymbol", "font": FONT,
             "x": -210, "y": y + 4, "object": id_fil}),
    (uid(), {"classDefinition": "sap.cdw.querybuilder.ui.RenameSymbol", "x": -90, "y": y + 4, "object": id_prj}),
    (uid(), {"classDefinition": "sap.cdw.querybuilder.ui.CalculatedSymbol", "x": 30, "y": y + 4, "object": id_cal}),
    (uid(), {"classDefinition": "sap.cdw.querybuilder.ui.OutputSymbol", "x": 150, "y": y,
             "width": 140, "height": 40, "object": id_out}),
]
symbols = {}
for k, (sid, sdef) in enumerate(chain):
    contents[sid] = sdef
    symbols[sid] = {"name": sdef["name"]} if "name" in sdef else {}
for (a, adef), (b, bdef) in zip(chain, chain[1:]):
    x1 = adef["x"] + adef.get("width", 48)
    x2 = bdef["x"]
    aid = uid()
    contents[aid] = {"classDefinition": "sap.cdw.querybuilder.ui.AssociationSymbol",
                     "points": f"{x1},0 {x2},0", "contentOffsetX": 5, "contentOffsetY": 5,
                     "sourceSymbol": a, "targetSymbol": b}
    symbols[aid] = {}
contents[id_dia] = {"classDefinition": "sap.cdw.querybuilder.ui.Diagram", "symbols": symbols}

# ---------------- CSN ----------------
elements, columns = {}, []
for n, l, ln, nn in cols_prj:
    se = src_def["elements"][n]
    el = {"@EndUserText.label": l, "type": se["type"], "length": se.get("length")}
    col = {"as": nn, "ref": [ORIGEN, n]}
    if se.get("key"):
        el.update(key=True, notNull=True)
        col["key"] = True
    elements[nn] = el
    columns.append(col)
elements[CALCULADA["name"]] = {"@EndUserText.label": CALCULADA["label"], "type": "cds.String",
                               "length": CALCULADA["length"]}
columns.append({"as": CALCULADA["name"], "xpr": CALCULADA["xpr"]})

csn = {
    "definitions": {
        VISTA: {
            "kind": "entity",
            "elements": elements,
            "query": {"SELECT": {
                "from": {"ref": [ORIGEN]},
                "columns": columns,
                "where": [{"ref": [ORIGEN, FILTRO_COL]}, "=", {"val": FILTRO_VAL}],
            }},
            "@EndUserText.label": LABEL,
            "@ObjectModel.modelingPattern": {"#": "DATA_STRUCTURE"},
            "@ObjectModel.supportedCapabilities": [{"#": "DATA_STRUCTURE"}],
            "@DataWarehouse.consumption.external": EXPUESTA,
        }
    },
    "editorSettings": {
        VISTA: {
            "editor": {"lastModifier": "GRAPHICALVIEWBUILDER", "default": "GRAPHICALVIEWBUILDER"},
            "uiModel": json.dumps({"contents": contents}, ensure_ascii=False, separators=(",", ":")),
        }
    },
}

out = HERE / f"{VISTA}.json"
out.write_text(json.dumps(csn, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------------- Comprobaciones ----------------
ui = json.loads(csn["editorSettings"][VISTA]["uiModel"])["contents"]
for i, e in ui.items():
    for ref in ("successorNode", "successorElement", "object", "sourceSymbol", "targetSymbol", "output"):
        if ref in e:
            assert e[ref] in ui, f"{i}.{ref} -> {e[ref]} no existe"
assert set(elements) == {c["as"] for c in columns}
print(f"OK {out.name}: {len(elements)} columnas, {len(ui)} objetos en uiModel")
print("Columnas:", ", ".join(elements))
