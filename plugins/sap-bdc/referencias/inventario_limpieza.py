"""Genera un inventario de limpieza a partir de evidencia local. No llama a SAP."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import os
from pathlib import Path
import re
import sys

from gestionar_inventario import TIPOS_CLI, inventario_actual, objeto_por_nombre

REF = Path(__file__).resolve().parent
sys.path[:0] = [str(REF / "csn"), str(REF / "documentos")]
from resumir_linaje import referencias, lista, mapa
from validar_csn import CONTENEDORES, cargar, inspeccionar


def espacio_local(raiz, tenant, espacio):
    for nombre in (tenant, espacio):
        if not nombre or nombre in {".", ".."} or re.search(r'[\\/:]', nombre):
            raise ValueError("Usa el alias y el nombre técnico, sin rutas.")
    base = raiz / tenant
    ruta = base / "espacios" / espacio
    if base.resolve() != base or ruta.resolve() != ruta or not (base / "tenant.cmd").is_file() or not ruta.is_dir():
        raise ValueError(f"El espacio {espacio} no pertenece al tenant local seleccionado.")
    return ruta


def inventario(ruta):
    copia, metadata = inventario_actual(ruta)
    objetos = {}
    disponibles, errores = [], []
    tipos = set(TIPOS_CLI)
    tipos.update(p.stem for p in copia.glob("*.json") if re.fullmatch(r"[a-z]+(?:-[a-z]+)+", p.stem))
    for tipo in sorted(tipos):
        archivo = copia / f"{tipo}.json"
        if not archivo.exists():
            continue
        if archivo.resolve().parent != copia.resolve():
            errores.append(tipo)
            continue
        try:
            registros = objeto_por_nombre(archivo)
        except (ValueError, OSError):
            errores.append(tipo)
            continue
        disponibles.append(tipo)
        objetos.update(((ruta.name, tipo, nombre), r) for nombre, r in registros.items())
    return objetos, {"espacio": ruta.name, "fecha_utc": (metadata or {}).get("exportada_utc"),
                     "familias": disponibles, "familias_base_sin_exportacion": sorted(set(TIPOS_CLI) - set(disponibles)),
                     "familias_con_error": errores}


def despliegue(registro):
    estados = set()
    if type(registro.get("deployed")) is bool:
        estados.add("desplegado" if registro["deployed"] else "sin_desplegar")
    for campo in ("deploymentStatus", "status"):
        valor = str(registro.get(campo, "")).lower().replace("-", "_").replace(" ", "_")
        if valor == "deployed" or (campo == "deploymentStatus" and valor == "deployed_with_changes"):
            estados.add("desplegado")
        if valor in {"not_deployed", "never_deployed"}:
            estados.add("sin_desplegar")
    return next(iter(estados)) if len(estados) == 1 else "no_comprobado"


def exportaciones(ruta, carpeta, indice):
    if carpeta is not None:
        if not carpeta.resolve().is_relative_to(ruta):
            raise ValueError("Las exportaciones CSN deben estar dentro de su propio espacio.")
        for archivo in sorted(carpeta.glob("*.json")):
            if archivo.resolve().parent == carpeta.resolve():
                yield archivo.stem, archivo
        return

    sufijos = ("_desplegada", "_desplegado", "_leida", "_leido", "_releida", "_releido")
    candidatos = defaultdict(lambda: defaultdict(list))
    for directorio, subdirs, archivos in os.walk(ruta):
        base = Path(directorio)
        subdirs[:] = sorted(d for d in subdirs
                            if not d.startswith((".", "_"))
                            and d.lower() not in {"inventario", "historial", "borrados", "backups"}
                            and not d.lower().startswith(("backup_", "limpieza_"))
                            and (base / d).resolve() == base / d)
        for fichero in sorted(archivos):
            if not fichero.endswith(".json") or fichero.startswith("_"):
                continue
            archivo = base / fichero
            if archivo.resolve().parent != base:
                continue
            nombre = archivo.stem
            canonico = base == ruta / "csn"
            if not canonico:
                sufijo = next((s for s in sufijos if nombre.endswith(s)), None)
                if sufijo is None:
                    continue
                nombre = nombre[:-len(sufijo)]
            if (ruta.name, nombre) in indice:
                candidatos[nombre][canonico].append(archivo)
    for nombre, grupo in sorted(candidatos.items()):
        archivos = grupo.get(True) or grupo[False]
        # Una copia explícita del espacio tiene prioridad. Si hay varias, evita elegir por fecha del disco.
        if len(archivos) == 1:
            yield nombre, archivos[0]
            continue
        try:
            primero = archivos[0].read_bytes()
            if any(archivo.read_bytes() != primero for archivo in archivos[1:]):
                yield nombre, None
                continue
        except OSError:
            yield nombre, None
            continue
        yield nombre, archivos[0]


def definiciones(ruta, carpeta, indice):
    datos, incidencias = {}, []
    for nombre, archivo in exportaciones(ruta, carpeta, indice):
        claves = indice.get((ruta.name, nombre), ())
        if archivo is None or len(claves) > 1:
            incidencias.append(nombre)
            continue
        if not claves or nombre.startswith("_"):
            continue
        clave = claves[0]
        evidencia = archivo.relative_to(ruta).as_posix()
        try:
            csn = cargar(archivo)
            contenedores = [c for c in CONTENEDORES if nombre in mapa(mapa(csn).get(c))]
            if len(contenedores) != 1:
                incidencias.append(evidencia)
                continue
            contenedor = contenedores[0]
            errores, _ = inspeccionar(archivo, csn, nombre)
            objeto = mapa(csn[contenedor][nombre])
            refs = set(referencias(nombre, objeto, csn))
            if contenedor == "replicationflows":
                for tarea in lista(mapa(objeto.get("contents")).get("replicationTasks")):
                    destino = mapa(mapa(tarea).get("targetObject")).get("name")
                    if isinstance(destino, str) and destino:
                        refs.add(("destino_replica", destino))
            datos[clave] = (evidencia, errores, refs)
        except (OSError, ValueError, RecursionError):
            incidencias.append(evidencia)
    return datos, incidencias


def generar(raiz, tenant, principal, otros=(), carpetas=None):
    if raiz.resolve() != raiz:
        raise ValueError("El workspace debe estar resuelto.")
    espacios = dict.fromkeys((principal, *otros))
    rutas = {e: espacio_local(raiz, tenant, e) for e in espacios}
    if set(carpetas or {}) - rutas.keys():
        raise ValueError("Se indicaron CSN para un espacio ajeno al alcance.")
    registros, cobertura = {}, {}
    indice, por_nombre = defaultdict(list), defaultdict(list)
    for espacio, ruta in rutas.items():
        objetos, cobertura[espacio] = inventario(ruta)
        registros.update(objetos)
        for clave in objetos:
            indice[(clave[0], clave[2])].append(clave)
            por_nombre[clave[2]].append(clave)
    csns = {}
    for espacio, ruta in rutas.items():
        carpeta = (carpetas or {}).get(espacio)
        if carpeta is not None and not carpeta.is_absolute():
            carpeta = ruta / carpeta
        datos, incidencias = definiciones(ruta, carpeta, indice)
        csns.update(datos)
        cobertura[espacio].update(objetos=sum(k[0] == espacio for k in registros),
                                  csn_revisados=len(datos), csn_sin_identificar=len(incidencias),
                                  muestra_incidencias_csn=incidencias[:5])

    consumidores, ambiguos, no_resueltas = defaultdict(set), set(), defaultdict(set)
    for origen, (_, _, refs) in csns.items():
        for clase, nombre in refs:
            prefijo, sep, objeto = nombre.partition(".")
            if sep and prefijo in rutas:
                destinos = indice.get((prefijo, objeto), ())
            else:
                destinos = indice.get((origen[0], nombre)) or por_nombre.get(nombre, ())
            if len(destinos) == 1 and destinos[0] != origen:
                consumidores[destinos[0]].add((*origen, clase))
            elif len(destinos) > 1:
                ambiguos.update(destinos)
                no_resueltas[origen].add(nombre)
            elif not destinos:
                no_resueltas[origen].add(nombre)

    filas = []
    for clave, registro in sorted(registros.items()):
        espacio, tipo, nombre = clave
        if espacio != principal:
            continue
        archivo, errores, _ = csns.get(clave, ("", [], set()))
        estado = despliegue(registro)
        refs = sorted(consumidores[clave])
        hallazgos, recomendaciones = [], []
        if errores:
            hallazgos.append("error_estructural")
            recomendaciones.append("Corregir los errores y revisar impacto en los consumidores.")
        if estado == "sin_desplegar":
            hallazgos.append("sin_desplegar")
            recomendaciones.append("Confirmar con el responsable si es un borrador activo.")
        if no_resueltas[clave]:
            hallazgos.append("referencias_sin_resolver")
            recomendaciones.append("Verificar las dependencias en los espacios o fuentes correspondientes.")
        if not refs and archivo and not errores and clave not in ambiguos:
            hallazgos.append("sin_consumidores_detectados")
            recomendaciones.append("Verificar propietarios, consumidores externos y otros espacios antes de valorar retirada.")
        if not archivo or clave in ambiguos or estado == "no_comprobado":
            hallazgos.append("evidencia_incompleta")
            recomendaciones.append("Completar la evidencia de definición, despliegue o referencias ambiguas.")
        filas.append({"tenant": tenant, "espacio": espacio, "tipo": tipo, "objeto": nombre,
                      "despliegue": estado, "consumidores": refs, "csn": archivo,
                      "errores": errores, "referencias_sin_resolver": sorted(no_resueltas[clave]),
                      "hallazgos": hallazgos, "recomendaciones": recomendaciones})
    resumen = {"tenant": tenant, "espacio": principal, "cobertura": list(cobertura.values()),
               "total_objetos": len(filas), "hallazgos": dict(Counter(h for f in filas for h in f["hallazgos"])),
               "consumo_externo": "no auditado"}
    return resumen, filas


def guardar(salida, resumen, filas):
    salida.mkdir(parents=True, exist_ok=False)
    for nombre, datos in (("resumen", resumen), ("inventario", filas)):
        (salida / f"{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    campos = ("tenant", "espacio", "tipo", "objeto", "despliegue", "consumidores", "csn", "errores",
              "referencias_sin_resolver", "hallazgos", "recomendaciones")
    with (salida / "inventario.csv").open("w", encoding="utf-8-sig", newline="") as archivo:
        csv_out = csv.DictWriter(archivo, campos)
        csv_out.writeheader()
        for fila in filas:
            valores = {k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k, v in fila.items()}
            csv_out.writerow({k: "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v
                              for k, v in valores.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("tenant")
    parser.add_argument("espacio")
    parser.add_argument("--consumidores", action="append", default=[], metavar="ESPACIO")
    parser.add_argument("--csn", nargs=2, action="append", default=[], metavar=("ESPACIO", "CARPETA"))
    parser.add_argument("--salida", required=True, type=Path)
    args = parser.parse_args()
    carpetas = {e: Path(p) for e, p in args.csn}
    if len(carpetas) != len(args.csn):
        parser.error("Indica una sola carpeta CSN por espacio.")
    try:
        resumen, filas = generar(args.workspace.resolve(), args.tenant, args.espacio, args.consumidores, carpetas)
        guardar(args.salida, resumen, filas)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps({**resumen, "salida": str(args.salida)}, ensure_ascii=True))


if __name__ == "__main__":
    main()
