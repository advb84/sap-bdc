"""Descubre las operaciones anunciadas por el CLI instalado, sin conectarse a SAP."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from gestionar_inventario import comando_cli


def ayuda(cli, *args):
    resultado = subprocess.run([*cli, *args], capture_output=True, encoding="utf-8-sig",
                               timeout=20, check=False)
    if resultado.returncode or not resultado.stdout.strip():
        raise ValueError(f"El CLI no devolvió ayuda para {' '.join(args)}.")
    return resultado.stdout


def comandos(texto):
    bloque = re.search(r"(?m)^Commands:\s*\r?\n((?:[ \t]+[^\r\n]+\r?\n?)+)", texto)
    if not bloque:
        raise ValueError("No se encontró la sección Commands en la ayuda del CLI.")
    nombres = re.findall(r"(?m)^  ([a-z][a-z0-9-]*)(?:[ \t]|$)", bloque[1])
    return sorted(set(nombres) - {"help"})


def ficha(cli, tipo=None, *, cache, refrescar=False):
    version = ayuda(cli, "--version").strip()
    clave = hashlib.sha256(json.dumps([1, cli, version]).encode()).hexdigest()[:20]
    archivo = cache / f"cli-{clave}.json"
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8")) if not refrescar else {}
        if not isinstance(datos, dict):
            datos = {}
    except (OSError, ValueError):
        datos = {}

    anterior = json.dumps(datos, sort_keys=True)
    if not datos.get("familias"):
        datos = {"familias": comandos(ayuda(cli, "objects", "--help")), "operaciones": {}}
    if tipo and tipo not in datos["familias"]:
        raise ValueError(f"El CLI {version} no anuncia esa familia. Consulta el catálogo sin argumentos.")
    if tipo and tipo not in datos["operaciones"]:
        datos["operaciones"][tipo] = comandos(ayuda(cli, "objects", tipo, "--help"))
    if json.dumps(datos, sort_keys=True) != anterior:
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=cache, encoding="utf-8", mode="w", delete=False) as salida:
            temporal = Path(salida.name)
            json.dump(datos, salida, ensure_ascii=False)
        try:
            temporal.replace(archivo)
        finally:
            temporal.unlink(missing_ok=True)
    resultado = {"version_cli": version, "evidencia": "ayuda_local"}
    if tipo:
        return {**resultado, "familia": tipo, "operaciones_anunciadas": datos["operaciones"][tipo]}
    return {**resultado, "familias": datos["familias"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("familia", nargs="?")
    parser.add_argument("--refrescar", action="store_true", help="vuelve a consultar la ayuda")
    args = parser.parse_args()
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache")
    try:
        resultado = ficha(comando_cli(), args.familia, cache=base / "sap-bdc" / "capacidades-cli",
                          refrescar=args.refrescar)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(resultado, ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
