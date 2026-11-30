"""Configuraciones de ejemplo para vistas GRÁFICAS por semántica (usa vista_grafica.py).

Generan los ejemplos validados:
  ejemplo_vista_grafica.json            relacional: Filter + Projection (quita/renombra) + Calculated
  ejemplo_vista_grafica_texto.json      texto: clave + idioma (calculado) + texto, con Text Element en la clave
  ejemplo_vista_grafica_dimension.json  dimensión: asociación de texto + jerarquía padre-hijo (padre calculado)
  ejemplo_vista_grafica_fact.json       fact: filtro, medidas (renombradas y calculada), asociación a la dimensión
  ejemplo_vista_grafica_join.json       GRAFO: LEFT JOIN atributos + textos, proyección quita la clave repetida (COL#2)
  ejemplo_vista_grafica_agregacion.json GRAFO: proyección -> calculada (=1) -> agregación SUM por país y moneda
  ejemplo_vista_grafica_union.json      GRAFO: dos ramas (una con filtro) renombradas a columnas comunes -> UNION ALL
Las 4 primeras usan la forma CADENA (un origen); las 3 últimas la forma GRAFO (cfg["nodos"]).

Uso en un desarrollo:
  1. Copia este fichero a la carpeta del desarrollo como gen.py.
  2. Exporta con `read` el CSN de cada origen a ref\<ORIGEN>.json.
  3. Adapta nombres, columnas y semántica (valida los nombres con la norma) y ejecuta `python -I gen.py`.
  4. Crea en orden de dependencias: texto -> dimensión -> fact.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # en un desarrollo: ruta a referencias/csn
from vista_grafica import build_view, save  # noqa: E402

HERE = pathlib.Path(__file__).parent
REF = HERE / "ref"   # CSN de los orígenes exportados con `read`

# ---------- Relacional ----------
RELACIONAL = {
    "nombre": "2VR_FI_SOCIEDAD_GRAFICA", "label": "Sociedad (ejemplo vista gráfica)", "semantica": "relacional", "expuesta": True,
    "origen": {"nombre": "0COMP_CODE_ATTR", "csn": REF / "0COMP_CODE_ATTR.json"},
    "columnas": ["BUKRS", "LAND1", "WAERS", "KTOPL", "PERIV"], "renombrar": {"WAERS": ("MONEDA", "Moneda")},
    "filtro": {"col": "LAND1", "val": "ES"},
    "calculadas": [{"name": "SOCIEDAD_PAIS", "label": "Sociedad - País", "type": "cds.String", "length": 8,
                    "expression": "BUKRS || '-' || LAND1",
                    "cxn": {"xpr": [{"ref": ["0COMP_CODE_ATTR", "BUKRS"]}, "||", {"val": "-"}, "||", {"ref": ["0COMP_CODE_ATTR", "LAND1"]}]}}],
}

# ---------- Texto ----------
TEXTO = {
    "nombre": "2VT_FI_SOCIEDAD", "label": "Sociedad - Textos", "semantica": "texto", "expuesta": True,
    "origen": {"nombre": "0COMP_CODE_TEXT", "csn": REF / "0COMP_CODE_TEXT.json"},
    "columnas": ["BUKRS", "TXTMD"],
    "renombrar": {"TXTMD": ("TXTMD", "Denominación de la sociedad")},
    "calculadas": [{"name": "IDIOMA", "label": "Idioma", "type": "cds.String", "length": 2,   # el origen no trae idioma
                    "expression": "'ES'", "cxn": {"val": "ES"}}],
    "claves": ["BUKRS", "IDIOMA"],
    "idioma": "IDIOMA", "texto": "TXTMD",          # BUKRS recibe TXTMD como Text Element automáticamente
}
COLS_TEXTO = [  # columnas de la vista de texto (destino de la asociación de texto)
    {"name": "BUKRS", "label": "Sociedad", "type": "cds.String", "length": 4, "key": True},
    {"name": "TXTMD", "label": "Denominación de la sociedad", "type": "cds.String", "length": 25},
    {"name": "IDIOMA", "label": "Idioma", "type": "cds.String", "length": 2, "key": True},
]

# ---------- Dimensión (asociación de texto + jerarquía padre-hijo) ----------
DIMENSION = {
    "nombre": "2VD_FI_SOCIEDAD", "label": "Sociedad", "semantica": "dimension", "expuesta": True,
    "origen": {"nombre": "0COMP_CODE_ATTR", "csn": REF / "0COMP_CODE_ATTR.json"},
    "columnas": ["BUKRS", "LAND1", "WAERS", "KTOPL", "PERIV"],
    "renombrar": {"WAERS": ("MONEDA", "Moneda")},
    "calculadas": [{"name": "SOCIEDAD_PADRE", "label": "Sociedad superior", "type": "cds.String", "length": 4,
                    "expression": "CASE WHEN BUKRS = '1000' THEN NULL ELSE '1000' END",
                    "cxn": {"xpr": ["case", "when", {"ref": ["BUKRS"]}, "=", {"val": "1000"}, "then", {"val": None},
                                    "else", {"val": "1000"}, "end"]}}],
    "asociaciones": [{"name": "_Texto", "label": "Sociedad - Textos", "tipo": "texto",
                      "destino": {"nombre": "2VT_FI_SOCIEDAD", "label": "Sociedad - Textos", "dataCategory": "TEXT",
                                  "columnas": COLS_TEXTO},
                      "on": [("BUKRS", "BUKRS")]}],
    "jerarquia": {"name": "SociedadJerarquia", "label": "Jerarquía de sociedades", "padre": "SOCIEDAD_PADRE", "hijo": "BUKRS"},
}
COLS_DIM = [
    {"name": "BUKRS", "label": "Sociedad", "type": "cds.String", "length": 4, "key": True},
    {"name": "LAND1", "label": "Clave de país", "type": "cds.String", "length": 3},
    {"name": "MONEDA", "label": "Moneda", "type": "cds.String", "length": 5},
    {"name": "KTOPL", "label": "Plan de cuentas", "type": "cds.String", "length": 4},
    {"name": "PERIV", "label": "Variante de ejercicio", "type": "cds.String", "length": 2},
    {"name": "SOCIEDAD_PADRE", "label": "Sociedad superior", "type": "cds.String", "length": 4},
]

# ---------- Fact (medidas + asociación a la dimensión) ----------
FACT = {
    "nombre": "2VF_FI_PARTIDAS_MAYOR", "label": "Partidas de mayor", "semantica": "fact", "expuesta": True,
    "origen": {"nombre": "0FI_GL_4", "csn": REF / "0FI_GL_4.json"},
    "columnas": ["BUKRS", "GJAHR", "FISCPER", "BELNR", "BUZEI", "HKONT", "SHKZG", "WAERS", "DMSOL", "DMHAB"],
    "renombrar": {"WAERS": ("MONEDA", "Moneda"), "DMSOL": ("IMPORTE_DEBE", "Importe debe"), "DMHAB": ("IMPORTE_HABER", "Importe haber")},
    "claves": [],
    "filtro": {"col": "BUKRS", "val": "1000"},
    "calculadas": [{"name": "IMPORTE_SALDO", "label": "Saldo (debe - haber)", "type": "cds.Decimal", "precision": 15, "scale": 2,
                    "expression": "IMPORTE_DEBE - IMPORTE_HABER",
                    "cxn": {"xpr": [{"ref": ["DMSOL"]}, "-", {"ref": ["DMHAB"]}]}}],
    "medidas": ["IMPORTE_DEBE", "IMPORTE_HABER", "IMPORTE_SALDO"],
    "asociaciones": [{"name": "_Sociedad", "label": "Sociedad", "tipo": "clave",
                      "destino": {"nombre": "2VD_FI_SOCIEDAD", "label": "Sociedad", "dataCategory": "DIMENSION", "columnas": COLS_DIM},
                      "on": [("BUKRS", "BUKRS")]}],
}

# ---------- GRAFO 1) Join: dimensión = atributos LEFT JOIN textos ----------
JOIN = {
    "nombre": "2VD_FI_SOCIEDAD_ATRIB_TEXTO", "label": "Sociedad con denominación (join)", "semantica": "dimension", "expuesta": True,
    "nodos": [
        {"id": "A", "tipo": "origen", "nombre": "0COMP_CODE_ATTR", "csn": REF / "0COMP_CODE_ATTR.json"},
        {"id": "T", "tipo": "origen", "nombre": "0COMP_CODE_TEXT", "csn": REF / "0COMP_CODE_TEXT.json"},
        {"id": "J", "tipo": "join", "izq": "A", "der": "T", "join": "left", "on": [("BUKRS", "BUKRS")]},
        {"id": "P", "tipo": "proyeccion", "entrada": "J", "quitar": ["BUKRS#2", "KKBER", "RCOMP"],   # BUKRS#2 = la del lado derecho
         "renombrar": {"WAERS": ("MONEDA", "Moneda"), "TXTMD": ("DENOMINACION", "Denominación de la sociedad")}},
    ],
    "textos": {"BUKRS": "DENOMINACION"},   # texto dentro de la propia dimensión
}

# ---------- GRAFO 2) Agregación: número de sociedades por país y moneda ----------
AGREGACION = {
    "nombre": "2VR_FI_SOCIEDADES_POR_PAIS", "label": "Sociedades por país (agregación)", "semantica": "relacional", "expuesta": True,
    "nodos": [
        {"id": "A", "tipo": "origen", "nombre": "0COMP_CODE_ATTR", "csn": REF / "0COMP_CODE_ATTR.json"},
        {"id": "P", "tipo": "proyeccion", "entrada": "A", "quitar": ["BUKRS", "KTOPL", "KKBER", "PERIV", "RCOMP"],
         "renombrar": {"WAERS": ("MONEDA", "Moneda")}},
        {"id": "C", "tipo": "calculadas", "entrada": "P", "columnas": [
            {"name": "NUM_SOCIEDADES", "label": "Número de sociedades", "type": "cds.Integer", "expression": "1", "cxn": {"val": 1}}]},
        {"id": "G", "tipo": "agregacion", "entrada": "C", "agregar": {"NUM_SOCIEDADES": "SUM"}},   # el resto agrupa
    ],
    "claves": [],
}

# ---------- GRAFO 3) Unión: catálogo de textos de dos objetos ----------
UNION = {
    "nombre": "2VR_FI_CATALOGO_TEXTOS", "label": "Catálogo de textos (unión)", "semantica": "relacional", "expuesta": True,
    "nodos": [
        {"id": "S", "tipo": "origen", "nombre": "0COMP_CODE_TEXT", "csn": REF / "0COMP_CODE_TEXT.json"},
        {"id": "SP", "tipo": "proyeccion", "entrada": "S", "renombrar": {"BUKRS": ("CODIGO", "Código"), "TXTMD": ("TEXTO", "Texto")}},
        {"id": "SC", "tipo": "calculadas", "entrada": "SP", "columnas": [
            {"name": "OBJETO", "label": "Objeto", "type": "cds.String", "length": 12, "expression": "'SOCIEDAD'", "cxn": {"val": "SOCIEDAD"}}]},
        {"id": "E", "tipo": "origen", "nombre": "0FM_AREA_TEXT", "csn": REF / "0FM_AREA_TEXT.json"},
        {"id": "EF", "tipo": "filtro", "entrada": "E", "col": "LANGU", "val": "S"},
        {"id": "EP", "tipo": "proyeccion", "entrada": "EF",
         "renombrar": {"FIKRS": ("CODIGO", "Código"), "TXTMD": ("TEXTO", "Texto"), "LANGU": ("IDIOMA", "Idioma")}},
        {"id": "EC", "tipo": "calculadas", "entrada": "EP", "columnas": [
            {"name": "OBJETO", "label": "Objeto", "type": "cds.String", "length": 12, "expression": "'ENTIDAD_CP'", "cxn": {"val": "ENTIDAD_CP"}}]},
        {"id": "U", "tipo": "union", "entradas": ["SC", "EC"], "all": True},   # IDIOMA falta en la rama 1 -> NULL
    ],
    "claves": [],
}

if __name__ == "__main__":
    for cfg in (TEXTO, DIMENSION, FACT, JOIN, AGREGACION, UNION):
        save(build_view(cfg), HERE / f"{cfg['nombre']}.json")
