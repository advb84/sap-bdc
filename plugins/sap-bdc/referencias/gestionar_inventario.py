import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit


TIPOS_CLI = (
    "local-tables", "remote-tables", "views", "analytic-models", "replication-flows",
    "transformation-flows", "data-flows", "task-chains", "data-access-controls",
)
METADATOS = "metadatos.json"


def leer_json(archivo):
    return json.loads(archivo.read_text(encoding="utf-8-sig"))


def escribir_json(archivo, datos):
    archivo.write_text(json.dumps(datos, ensure_ascii=True, separators=(",", ":"), allow_nan=False) + "\n",
                       encoding="utf-8")


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def inventario_de(espacio):
    inventario = espacio / "inventario"
    if not inventario.resolve().is_relative_to(espacio):
        raise ValueError("el directorio inventario está fuera del espacio")
    return inventario


def identidad(espacio):
    if espacio.parent.name != "espacios" or not (espacio.parent.parent / "tenant.cmd").is_file():
        raise ValueError("selecciona un espacio dentro de <tenant>/espacios/ con tenant.cmd")
    return {"tenant": espacio.parent.parent.name, "espacio": espacio.name}


def copias(espacio):
    inventario = inventario_de(espacio)
    historial = inventario / "historial"
    if not historial.resolve().is_relative_to(inventario.resolve()):
        raise ValueError("el historial está fuera del inventario")
    resultado = []
    for carpeta in historial.glob("copia-*"):
        if not carpeta.is_dir() or carpeta.is_symlink() or carpeta.resolve().parent != historial.resolve():
            continue
        datos = leer_json(carpeta / METADATOS)
        if (not isinstance(datos, dict) or datos.get("version") != 1
                or datos.get("tipos") != list(TIPOS_CLI)
                or datos.get("tenant") != identidad(espacio)["tenant"]
                or datos.get("espacio") != espacio.name
                or not isinstance(datos.get("inicio_utc"), str)
                or not isinstance(datos.get("exportada_utc"), str)):
            raise ValueError(f"{carpeta.name}: metadatos de inventario no válidos")
        resultado.append((carpeta, datos))
    return sorted(resultado, key=lambda copia: (copia[1]["inicio_utc"], copia[0].name))


def inventario_actual(espacio):
    disponibles = copias(espacio)
    return disponibles[-1] if disponibles else (inventario_de(espacio), None)


def metadatos_iniciales(espacio):
    return {"version": 1, **identidad(espacio), "inicio_utc": ahora()}


def objeto_por_nombre(archivo):
    return validar_registros(leer_json(archivo), archivo.name)


def validar_registros(registros, etiqueta):
    if not isinstance(registros, list):
        raise ValueError(f"{etiqueta}: se esperaba una lista exportada por el CLI")
    objetos = {}
    for registro in registros:
        nombre = registro.get("technicalName") if isinstance(registro, dict) else None
        if not isinstance(nombre, str) or not nombre.strip():
            raise ValueError(f"{etiqueta}: registro sin technicalName")
        if nombre in objetos:
            raise ValueError(f"{etiqueta}: technicalName duplicado; revisa la paginación")
        objetos[nombre] = registro
    return objetos


def publicar(espacio, entrada):
    inventario = inventario_de(espacio)
    if (entrada.is_symlink() or entrada.resolve().parent != inventario.resolve()
            or not entrada.name.startswith(".preparacion-")):
        raise ValueError("usa una carpeta de preparación de este espacio")
    datos = leer_json(entrada / METADATOS)
    if (datos.get("version") != 1 or any(datos.get(k) != v for k, v in identidad(espacio).items())
            or not isinstance(datos.get("inicio_utc"), str)):
        raise ValueError("la preparación no corresponde al tenant y espacio seleccionados")

    historial = inventario / "historial"
    if not historial.resolve().is_relative_to(inventario.resolve()):
        raise ValueError("el historial está fuera del inventario")
    historial.mkdir(exist_ok=True)
    destino = historial / entrada.name.replace(".preparacion-", "copia-", 1)
    if destino.exists():
        raise ValueError("esta preparación ya se publicó")
    # La carpeta temporal y el destino comparten volumen. La copia solo se hace
    # visible en el historial cuando se han validado y escrito los nueve tipos.
    with tempfile.TemporaryDirectory(prefix=".validando-", dir=historial) as temporal:
        copia = Path(temporal) / "inventario"
        copia.mkdir()
        for tipo in TIPOS_CLI:
            archivo = entrada / f"{tipo}.json"
            if archivo.resolve().parent != entrada.resolve() or not archivo.is_file():
                raise ValueError(f"falta una exportación completa de {tipo}")
            escribir_json(copia / archivo.name, list(objeto_por_nombre(archivo).values()))
        datos.update(exportada_utc=ahora(), tipos=list(TIPOS_CLI))
        escribir_json(copia / METADATOS, datos)
        copia.rename(destino)
    return {"ruta": str(destino), **datos, "es_actual": inventario_actual(espacio)[0] == destino}


def host_del_tenant(espacio):
    cfg = espacio.parent.parent / "tenant.cmd"
    patron = re.compile(r'^\s*set\s+(?:"DSP_HOST=([^"]+)"|DSP_HOST=([^"]+))\s*$', re.IGNORECASE)
    encontrados = [m.group(1) or m.group(2).strip()
                   for linea in cfg.read_text(encoding="utf-8-sig").splitlines()
                   if (m := patron.fullmatch(linea))]
    if len(encontrados) != 1:
        raise ValueError("tenant.cmd debe definir DSP_HOST una sola vez")
    host = encontrados[0]
    url = urlsplit(host)
    _ = url.port
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.path not in ("", "/") or url.query or url.fragment
            or re.search(r"[\s\\]", host)):
        raise ValueError("DSP_HOST debe ser una URL HTTPS del tenant")
    return host


def comando_cli():
    if os.name == "nt":
        ejecutable = shutil.which("datasphere.exe")
        if ejecutable:
            return [ejecutable]
        shim = shutil.which("datasphere.cmd")
        if shim is None and os.environ.get("APPDATA"):
            alternativo = Path(os.environ["APPDATA"]) / "npm" / "datasphere.cmd"
            shim = str(alternativo) if alternativo.is_file() else None
        node = shutil.which("node")
        if shim and node:
            raiz = Path(shim).parent / "node_modules" / "@sap" / "datasphere-cli"
            if (raiz / "terminal.js").is_file():
                return [node, str(raiz / "terminal.js")]
    else:
        ejecutable = shutil.which("datasphere")
        if ejecutable:
            return [ejecutable]
    raise ValueError("no se encontró el CLI de SAP Datasphere o su ejecutable de Node")


def descargar_tipo(cli, tipo, espacio, host):
    vistos = {}
    pagina = 200
    while True:
        skip = len(vistos)
        comando = [*cli, "objects", tipo, "list", "--space", espacio,
                   "--top", str(pagina), "--skip", str(skip), "--host", host]
        respuesta = subprocess.run(comando, capture_output=True, encoding="utf-8-sig",
                                   timeout=120, check=False)
        if respuesta.returncode:
            raise ValueError(f"{tipo}, página {skip // pagina + 1}: el CLI devolvió un error")
        try:
            registros = json.loads(respuesta.stdout)
        except ValueError as error:
            raise ValueError(f"{tipo}, página {skip // pagina + 1}: salida JSON no válida") from error
        objetos = validar_registros(registros, tipo)
        if len(objetos) > pagina or vistos.keys() & objetos.keys():
            raise ValueError(f"{tipo}: páginas duplicadas o con tamaño inesperado")
        vistos.update(objetos)
        if len(objetos) < pagina:
            return list(vistos.values())


def actualizar(espacio):
    datos = metadatos_iniciales(espacio)
    host = host_del_tenant(espacio)
    cli = comando_cli()
    inventario = inventario_de(espacio)
    inventario.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".preparacion-", dir=inventario) as temporal:
        entrada = Path(temporal)
        escribir_json(entrada / METADATOS, datos)
        for tipo in TIPOS_CLI:
            escribir_json(entrada / f"{tipo}.json", descargar_tipo(cli, tipo, espacio.name, host))
        return publicar(espacio, entrada)


def diferencias(espacio):
    disponibles = copias(espacio)
    if len(disponibles) < 2:
        return {"estado": "sin_copia_anterior", "copias_completas": len(disponibles)}
    (antes, anterior), (despues, actual) = disponibles[-2:]
    tipos = {}
    for tipo in TIPOS_CLI:
        nombre = f"{tipo}.json"
        viejos = objeto_por_nombre(antes / nombre)
        nuevos = objeto_por_nombre(despues / nombre)
        altas = sorted(nuevos.keys() - viejos.keys())
        bajas = sorted(viejos.keys() - nuevos.keys())
        modificados = []
        for clave in sorted(viejos.keys() & nuevos.keys()):
            previo, reciente = viejos[clave], nuevos[clave]
            campos = sorted(campo for campo in previo.keys() | reciente.keys()
                            if campo not in previo or campo not in reciente or previo[campo] != reciente[campo])
            if campos:
                modificados.append({"technicalName": clave, "campos": campos})
        if altas or bajas or modificados:
            tipos[tipo] = {
                "total_altas": len(altas), "altas": altas[:10],
                "total_bajas": len(bajas), "bajas": bajas[:10],
                "total_modificados": len(modificados), "modificados": modificados[:10],
            }
    return {"estado": "comparadas", "anterior": anterior, "actual": actual, "tipos": tipos}


def main():
    parser = argparse.ArgumentParser(description="Gestiona copias locales de inventario exportado.")
    parser.add_argument("accion", choices=("actual", "actualizar", "cambios"))
    parser.add_argument("espacio", type=Path)
    args = parser.parse_args()
    espacio = args.espacio.resolve()
    try:
        if args.accion == "actualizar":
            resultado = actualizar(espacio)
        elif args.accion == "actual":
            ruta, datos = inventario_actual(espacio)
            resultado = {"ruta": str(ruta), "metadatos": datos}
        else:
            resultado = diferencias(espacio)
    except (OSError, ValueError, TypeError, AttributeError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))
    print(json.dumps(resultado, ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
