"""Servidor MCP local de metadatos de historias de SAP Analytics Cloud."""
import json
import os
import re
import time
import unicodedata
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener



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

    def cabeceras_oauth(self):
        oauth = url_segura(self.entorno["SAC_TOKEN_URL"])
        datos = urlencode({
            "grant_type": "client_credentials",
            "client_id": self.entorno["SAC_CLIENT_ID"],
            "client_secret": self.entorno["SAC_CLIENT_SECRET"],
        }).encode()
        token = self.leer_json(Request(oauth, data=datos))["access_token"]
        return {
            "Authorization": "Bearer " + token,
            "Accept": "application/json",
            "x-sap-sac-custom-auth": "true",
        }

    def leer_historias(self, host, cabeceras):
        historias = self.leer_json(Request(host + "/api/v1/stories?include=models", headers=cabeceras))
        if not isinstance(historias, list) or any(id_historia(h) is None for h in historias):
            raise ValueError("Formato de historias desconocido.")
        return historias

    def cargar(self):
        host = url_segura(self.entorno["SAC_HOST"], origen=True)
        return self.leer_historias(host, self.cabeceras_oauth())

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


def confirmar_copia_windows(mensaje):
    """El OK se recoge fuera de los argumentos de herramienta y de los hooks MCP."""
    if os.name != "nt":
        return False
    import ctypes

    # MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2 | MB_SETFOREGROUND
    return ctypes.windll.user32.MessageBoxW(
        None, mensaje, "SAP BDC - Autorizar copia en SAC", 0x00010234
    ) == 6


def copiar_historia_core(cliente, historia_id, carpeta, confirmar):
    if cliente.entorno.get("SAC_HABILITAR_COPIA") != "1":
        return {"estado": "copia deshabilitada"}
    if (not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", historia_id)
            or not carpeta.strip() or len(carpeta) > 256 or not carpeta.isprintable()
            or any(unicodedata.category(c).startswith("C") for c in carpeta)):
        raise ValueError("Indica un ID de historia y una carpeta de destino válidos.")
    host = url_segura(cliente.entorno["SAC_HOST"], origen=True)
    cabeceras = cliente.cabeceras_oauth()
    visibles = cliente.leer_historias(host, cabeceras)
    origen = next((h for h in visibles if id_historia(h) == historia_id), None)
    if origen is None:
        return {"estado": "historia de origen no visible"}
    nombre = origen.get("name")
    nombre = "".join(c if c.isprintable() else " " for c in nombre[:160]) if isinstance(nombre, str) else ""
    if not confirmar(
        f"Crear UNA copia de una historia de SAP Analytics Cloud.\n\n"
        f"Tenant: {host}\nHistoria: {nombre}\nID: {historia_id}\n"
        f"Carpeta destino: {carpeta}\nNombre de la copia: asignado por SAC.\n\n"
        "¿Autorizas esta escritura?"
    ):
        return {"estado": "cancelado"}

    http = build_opener(SinRedirecciones(), HTTPCookieProcessor(CookieJar()))
    try:
        solicitud = Request(host + "/api/v1/csrf", headers={**cabeceras, "x-csrf-token": "fetch"})
        with http.open(solicitud, timeout=20) as respuesta:
            csrf = respuesta.headers.get("x-csrf-token")
        if not csrf or not csrf.isascii() or any(c.isspace() for c in csrf):
            return {"estado": "SAC no proporcionó un token CSRF utilizable"}
    except HTTPError as error:
        error.close()
        return {"estado": "falló la preparación CSRF", "http": error.code}
    except (OSError, ValueError):
        return {"estado": "falló la preparación CSRF"}

    consulta = urlencode({"copyFrom": historia_id, "copyTo": carpeta})
    solicitud = Request(
        host + "/api/v1/stories?" + consulta, method="POST", data=b"",
        headers={**cabeceras, "x-csrf-token": csrf, "Content-Type": "application/json"},
    )
    cliente.vence = 0
    try:
        with http.open(solicitud, timeout=20) as respuesta:
            estado = respuesta.status
            if estado != 201:
                return {"estado": "copia sin verificar; revisa SAC antes de repetir", "http": estado}
            nuevo_id = None
            try:
                datos = respuesta.read(65537)
                if len(datos) <= 65536:
                    nuevo_id = id_historia(json.loads(datos))
            except (ValueError, OSError):
                pass
    except HTTPError as error:
        error.close()
        return {"estado": "copia sin verificar; revisa SAC antes de repetir", "http": error.code}
    except (OSError, ValueError):
        return {"estado": "copia sin verificar; revisa SAC antes de repetir"}

    resultado = {"estado": "creada según SAC", "http": 201, "verificada_en_listado": False}
    if not nuevo_id or nuevo_id == historia_id or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", nuevo_id):
        return resultado
    resultado["id"] = nuevo_id
    try:
        resultado["verificada_en_listado"] = any(
            id_historia(h) == nuevo_id for h in cliente.leer_historias(host, cabeceras)
        )
    except (ValueError, OSError):
        pass
    return resultado


def copiar_historia(historia_id: str, carpeta: str) -> dict:
    """Propone copiar una historia. Requiere confirmación humana en una ventana local Windows."""
    try:
        return copiar_historia_core(catalogo, historia_id, carpeta, confirmar_copia_windows)
    except (ValueError, KeyError, TypeError, OSError):
        raise RuntimeError("No se pudo preparar la copia. Comprueba el origen y los permisos SAC.") from None



if __name__ == "__main__":
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    mcp = FastMCP("SAP Analytics Cloud")
    mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False))(
        buscar_historias
    )
    if os.environ.get("SAC_HABILITAR_COPIA") == "1":
        mcp.tool(annotations=ToolAnnotations(
            readOnlyHint=False, destructiveHint=False, idempotentHint=False,
        ))(copiar_historia)
    mcp.run(transport="stdio")
