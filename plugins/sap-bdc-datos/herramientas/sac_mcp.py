"""Servidor MCP local de metadatos de historias de SAP Analytics Cloud."""
import json
import os
import time
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener



class SinRedirecciones(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def url_segura(valor, *, origen=False):
    url = urlsplit(valor)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or url.fragment or url.query
            or (origen and url.path not in ("", "/"))
            or any(c.isspace() or c == chr(92) for c in valor)):
        raise ValueError("Configura una URL HTTPS válida en el entorno local.")
    return valor.rstrip("/") if origen else valor


def id_historia(historia):
    if not isinstance(historia, dict):
        return None
    for campo in ("storyId", "id"):
        valor = historia.get(campo)
        if isinstance(valor, str) and valor.strip():
            return valor
    return None


class CatalogoSAC:
    def __init__(self, entorno):
        self.entorno = entorno
        self.http = build_opener(SinRedirecciones())
        self.historias = None
        self.vence = 0

    def leer_json(self, solicitud):
        with self.http.open(solicitud, timeout=20) as respuesta:
            datos = respuesta.read(16 * 1024 * 1024 + 1)
        if len(datos) > 16 * 1024 * 1024:
            raise ValueError("La respuesta superó el límite local.")
        return json.loads(datos)

    def cargar(self):
        host = url_segura(self.entorno["SAC_HOST"], origen=True)
        oauth = url_segura(self.entorno["SAC_TOKEN_URL"])
        datos = urlencode({
            "grant_type": "client_credentials",
            "client_id": self.entorno["SAC_CLIENT_ID"],
            "client_secret": self.entorno["SAC_CLIENT_SECRET"],
        }).encode()
        token = self.leer_json(Request(oauth, data=datos))["access_token"]
        historias = self.leer_json(Request(
            host + "/api/v1/stories?include=models",
            headers={
                "Authorization": "Bearer " + token,
                "Accept": "application/json",
                "x-sap-sac-custom-auth": "true",
            },
        ))
        if not isinstance(historias, list) or any(
            id_historia(h) is None
            for h in historias
        ):
            raise ValueError("Formato de historias desconocido.")
        return historias

    def buscar(self, *, texto="", modelo_sac_id="", limite=15, desde=0, refrescar=False):
        if not (1 <= limite <= 30 and desde >= 0):
            raise ValueError("Usa un límite de 1 a 30 y un desplazamiento no negativo.")
        if refrescar or self.historias is None or time.monotonic() >= self.vence:
            self.historias = self.cargar()
            self.vence = time.monotonic() + 300
        coincidencias = []
        sin_modelos_visibles = 0
        for historia in self.historias:
            sid = id_historia(historia)
            nombre = historia.get("name")
            nombre = nombre if isinstance(nombre, str) else ""
            modelos = historia.get("models")
            modelos = [m for m in modelos if isinstance(m, dict)] if isinstance(modelos, list) else []
            ids = set()
            for modelo in modelos:
                for campo in ("id", "modelId"):
                    valor = modelo.get(campo)
                    if isinstance(valor, str) and valor.strip():
                        ids.add(valor)
                        break
            ids = sorted(ids)
            conexion_visible = any(
                isinstance(m.get("remoteConnection"), dict) and bool(m["remoteConnection"])
                for m in modelos
            )
            sin_modelos_visibles += not ids
            if (texto.casefold() in f"{nombre} {sid}".casefold()
                    and (not modelo_sac_id or modelo_sac_id in ids)):
                coincidencias.append({
                    "id": sid[:128], "nombre": nombre[:160], "modelos_sac": [mid[:128] for mid in ids[:10]],
                    "total_modelos_visibles": len(ids),
                    "conexion_remota_visible": conexion_visible,
                })
        pagina = coincidencias[desde:desde + limite]
        return {
            "host_sac": urlsplit(self.entorno["SAC_HOST"]).netloc,
            "historias_visibles": len(self.historias),
            "historias_sin_modelo_visible": sin_modelos_visibles,
            "coincidencias": len(coincidencias),
            "historias": pagina,
            "siguiente_desde": desde + limite if desde + limite < len(coincidencias) else None,
            "consumo_datasphere": "sin comprobar",
        }


catalogo = CatalogoSAC(os.environ)


def buscar_historias(
    texto: str = "", modelo_sac_id: str = "", limite: int = 15,
    desde: int = 0, refrescar: bool = False,
) -> dict:
    """Busca historias y modelos visibles en SAC. Un ID SAC no prueba linaje Datasphere."""
    try:
        return catalogo.buscar(texto=texto, modelo_sac_id=modelo_sac_id, limite=limite,
                               desde=desde, refrescar=refrescar)
    except (ValueError, KeyError, TypeError, URLError, OSError):
        raise RuntimeError(
            "Consulta SAC fallida. Comprueba la configuración local, los permisos "
            "de Story Listing y la respuesta del tenant."
        ) from None


if __name__ == "__main__":
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    mcp = FastMCP("SAP Analytics Cloud (solo lectura)")
    mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False))(
        buscar_historias
    )
    mcp.run(transport="stdio")
