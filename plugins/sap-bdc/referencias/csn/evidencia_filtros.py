import json
import re


LIMITE = 480
SENSIBLE = re.compile(r"password|contrase(?:ñ|n)a|secret|access[_ -]?token|api[_ -]?key",
                      re.IGNORECASE)
TOKENS = re.compile(
    r"(?P<ignorar>\s+|--[^\r\n]*|/\*[\s\S]*?\*/)"
    r"|(?P<literal>'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\")"
    r"|(?P<palabra>[A-Za-z_][A-Za-z_0-9$]*)"
    r"|(?P<numero>[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)"
    r"|(?P<signo><=|>=|<>|!=|\|\||[.,();=<>+*/%?:-])"
)


def acotar(texto, *, clave):
    if SENSIBLE.search(texto):
        return {"estado": "omitido_por_posible_dato_sensible"}
    if len(texto) > LIMITE:
        return {"estado": "excede_limite", "caracteres": len(texto)}
    return {"estado": "extraido", clave: texto}


def filtro_csn(where):
    if not where:
        return {"estado": "sin_where_principal"}
    if not isinstance(where, list):
        return {"estado": "requiere_revision"}
    texto = json.dumps(where, separators=(",", ":"), ensure_ascii=False)
    evidencia = acotar(texto, clave="condicion")
    if "condicion" in evidencia:
        evidencia["condicion"] = where
    return evidencia


def filtro_sql(sql):
    """Extrae el WHERE de un SELECT simple, sin evaluar su equivalencia con CSN."""
    if not isinstance(sql, str) or not sql.strip():
        return {"estado": "sin_sql"}
    profundidad = 0
    posiciones = []
    pos = 0
    terminado = False
    while pos < len(sql):
        if sql.startswith("/*", pos) and "*/" not in sql[pos + 2:]:
            return {"estado": "requiere_revision"}
        token = TOKENS.match(sql, pos)
        if token is None:
            return {"estado": "requiere_revision"}
        pos = token.end()
        if token.lastgroup == "ignorar":
            if token[0].startswith("/*") and "/*" in token[0][2:]:
                return {"estado": "requiere_revision"}
            continue
        if terminado or (token[0] == ";" and profundidad):
            return {"estado": "requiere_revision"}
        if token[0] == ";":
            terminado = True
        if profundidad == 0:
            posiciones.append((token.lastgroup, token[0].upper(), token.start()))
        profundidad += (token[0] == "(") - (token[0] == ")")
        if profundidad < 0:
            return {"estado": "requiere_revision"}

    palabras = [(palabra, inicio) for clase, palabra, inicio in posiciones if clase == "palabra"]
    if profundidad or not palabras or posiciones[0][:2] != ("palabra", "SELECT"):
        return {"estado": "requiere_revision"}
    if any(palabra in {"UNION", "INTERSECT", "EXCEPT", "MINUS"} for palabra, _ in palabras):
        return {"estado": "requiere_revision"}
    where = [inicio for palabra, inicio in palabras if palabra == "WHERE"]
    if not where:
        return {"estado": "sin_where_principal"}
    if len(where) != 1:
        return {"estado": "requiere_revision"}
    inicio = where[0] + len("WHERE")
    finales = [p for _, palabra, p in posiciones
               if p >= inicio and palabra in {"GROUP", "HAVING", "ORDER", "LIMIT",
                                               "OFFSET", "FETCH", "FOR", "WITH", ";"}]
    original = sql[inicio:min(finales, default=len(sql))]
    # Se omiten comentarios y se normalizan los espacios entre tokens.
    condicion = " ".join(t[0] for t in TOKENS.finditer(original) if t.lastgroup != "ignorar")
    return acotar(condicion, clave="condicion") if condicion else {"estado": "requiere_revision"}
