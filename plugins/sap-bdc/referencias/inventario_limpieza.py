"""Genera un inventario de limpieza a partir de evidencia local. No llama a SAP."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import sys
import subprocess

from gestionar_inventario import TIPOS_CLI, comando_cli, host_del_tenant, inventario_actual, objeto_por_nombre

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


def generar(raiz, tenant, principal, otros=(), carpetas=None, pendientes=()):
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
            if estado == "desplegado":
                hallazgos.append("desplegado_sin_consumidores_detectados")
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
    if pendientes:
        seleccion = sorted(set(map(tuple, pendientes)))
        if len(seleccion) > 20:
            raise ValueError("Selecciona hasta 20 objetos para este lote.")
        if any(clave not in registros for clave in seleccion):
            raise ValueError("Cada objeto propuesto debe constar en el inventario de un espacio seleccionado.")
        resumen["plan_lectura"] = {
            "workspace": str(raiz), "tenant": tenant, "host": host_del_tenant(rutas[principal]),
            "objetos": [list(clave) for clave in seleccion if clave not in csns],
        }
    return resumen, filas


def huella(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def ejecutar_plan(archivo, confirmacion):
    plan = json.loads(archivo.read_text(encoding="utf-8"))
    if huella(plan) != confirmacion:
        raise ValueError("La confirmación no coincide con el plan presentado.")
    raiz = Path(plan["workspace"]).resolve()
    tenant = plan["tenant"]
    seleccion = [tuple(objeto) for objeto in plan["objetos"]]
    if not seleccion or len(seleccion) > 20 or len(set(seleccion)) != len(seleccion):
        raise ValueError("El plan debe contener entre 1 y 20 objetos distintos.")

    rutas = {}
    por_espacio = defaultdict(list)
    for espacio, tipo, nombre in seleccion:
        if not re.fullmatch(r"[a-z]+(?:-[a-z]+)*", tipo) or not re.fullmatch(r"[\w.:-]+", nombre):
            raise ValueError("El tipo o nombre técnico no es válido para una lectura automática.")
        if nombre.endswith(".") or PureWindowsPath(f"{nombre}.json").is_reserved():
            raise ValueError("El nombre técnico no es portable como archivo.")
        por_espacio[espacio].append((espacio, tipo, nombre))

    pendientes, reutilizados = [], []
    for espacio, objetos in por_espacio.items():
        ruta = rutas[espacio] = espacio_local(raiz, tenant, espacio)
        if host_del_tenant(ruta) != plan["host"]:
            raise ValueError("Cambió el host del tenant. Genera otro plan y solicita confirmación.")
        registros, _ = inventario(ruta)
        if any(clave not in registros for clave in objetos):
            raise ValueError("Cambió el inventario. Genera otro plan y solicita confirmación.")
        indice = defaultdict(list)
        for clave in registros:
            indice[(clave[0], clave[2])].append(clave)
        if any(len(indice[(espacio, clave[2])]) != 1 for clave in objetos):
            raise ValueError("El nombre técnico es ambiguo en el espacio. Requiere revisión manual.")
        locales, _ = definiciones(ruta, None, indice)
        destino = ruta / "csn"
        if destino.resolve() != destino:
            raise ValueError("La carpeta de destino no pertenece al espacio.")
        for clave in objetos:
            if clave in locales:
                reutilizados.append(clave)
            else:
                pendientes.append(clave)

    cli = comando_cli() if pendientes else None
    guardados, errores = [], []
    for espacio, tipo, nombre in pendientes:
        ruta = rutas[espacio]
        # Los nombres con dos puntos no son nombres de archivo portátiles. El inventario los conserva.
        if ":" in nombre:
            errores.append([espacio, tipo, nombre, "nombre de archivo no portable"])
            continue
        destino = ruta / "csn" / f"{nombre}.json"
        try:
            if destino.exists() or destino.is_symlink():
                errores.append([espacio, tipo, nombre, "ya existe un archivo local sin validar"])
                continue
            respuesta = subprocess.run(
                [*cli, "objects", tipo, "read", "--space", espacio,
                 "--technical-name", nombre, "--host", plan["host"]],
                capture_output=True, encoding="utf-8-sig", timeout=60, check=False,
            )
            if respuesta.returncode:
                errores.append([espacio, tipo, nombre, "el CLI no pudo leer el objeto"])
                continue
            doc = json.loads(respuesta.stdout)
            if sum(nombre in mapa(mapa(doc).get(c)) for c in CONTENEDORES) != 1:
                errores.append([espacio, tipo, nombre, "la definición no identifica el objeto solicitado"])
                continue
            destino.parent.mkdir(exist_ok=True)
            with destino.open("x", encoding="utf-8") as salida:
                salida.write(respuesta.stdout)
            guardados.append([espacio, tipo, nombre])
        except (OSError, ValueError, subprocess.TimeoutExpired):
            errores.append([espacio, tipo, nombre, "no se pudo guardar una definición válida"])
    return {"guardados": guardados, "reutilizados": reutilizados, "errores": errores}


def informe_legible(resumen, filas):
    def celda(valor):
        return str(valor).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", " ").replace("\r", " ")

    contadores = resumen["hallazgos"]
    lineas = [
        f"# Limpieza de {celda(resumen['tenant'])} / {celda(resumen['espacio'])}", "",
        f"**{resumen['total_objetos']} objetos en el inventario.** El informe usa las copias indicadas abajo.",
        "",
        "| Espacio revisado | Objetos | CSN revisados | Fecha de la copia (UTC) |",
        "|---|---:|---:|---|",
    ]
    for ambito in resumen["cobertura"]:
        lineas.append(f"| {celda(ambito['espacio'])} | {ambito['objetos']} | {ambito['csn_revisados']} | "
                      f"{celda(ambito['fecha_utc'] or 'Sin fecha')} |")
    total_estado_desconocido = sum(f["despliegue"] == "no_comprobado" for f in filas)
    lineas += ["", f"**Despliegue sin comprobar en {total_estado_desconocido} objetos.** "
               "El consumo en SAC, AFO y otras fuentes externas queda por verificar.", ""]
    grupos = (
        ("error_estructural", "Errores estructurales", "Revisar el error y su impacto antes de corregir."),
        ("desplegado_sin_consumidores_detectados", "Desplegados sin consumidores detectados",
         "Confirmar con el responsable y revisar el consumo externo."),
        ("sin_desplegar", "Sin desplegar", "Confirmar si sigue siendo un borrador activo."),
        ("referencias_sin_resolver", "Dependencias por comprobar", "Buscar la referencia en su espacio o fuente."),
        ("sin_consumidores_detectados", "Sin consumidores detectados, con despliegue pendiente de comprobar",
         "Comprobar el despliegue y el uso antes de decidir."),
    )
    for codigo, titulo, accion in grupos:
        casos = [f for f in filas if codigo in f["hallazgos"] and (
            codigo != "sin_consumidores_detectados" or f["despliegue"] == "no_comprobado")]
        lineas += [f"## {titulo} ({len(casos)})", ""]
        if casos:
            ordenados = sorted(casos, key=lambda f: (-len(f["consumidores"]), f["objeto"]))
            lineas += [f"- **{celda(f['objeto'])}** · {celda(f['tipo'])}. {accion}" for f in ordenados[:20]]
            if len(casos) > 20:
                lineas.append(f"- Otros {len(casos) - 20} en el CSV.")
        else:
            lineas.append("Ninguno confirmado con la evidencia disponible.")
        lineas.append("")
    lineas += [f"**Evidencia incompleta en {contadores.get('evidencia_incompleta', 0)} objetos.** "
               "Completa solo lo necesario para la decisión. Un objeto sin referencias observadas puede seguir en uso.",
               "", "[Ver el CSV completo](inventario.csv)", ""]
    return "\n".join(lineas)


def guardar(salida, resumen, filas):
    salida.mkdir(parents=True, exist_ok=False)
    if (plan := resumen.pop("plan_lectura", None)) is not None:
        resumen["lecturas_faltantes"] = plan["objetos"]
        if plan["objetos"]:
            (salida / "plan-lectura.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
            resumen["huella_plan"] = huella(plan)
            resumen["host_lectura"] = plan["host"]
    for nombre, datos in (("resumen", resumen), ("inventario", filas)):
        (salida / f"{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    (salida / "resumen.md").write_text(informe_legible(resumen, filas), encoding="utf-8")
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
    parser.add_argument("workspace", type=Path, nargs="?")
    parser.add_argument("tenant", nargs="?")
    parser.add_argument("espacio", nargs="?")
    parser.add_argument("--consumidores", action="append", default=[], metavar="ESPACIO")
    parser.add_argument("--csn", nargs=2, action="append", default=[], metavar=("ESPACIO", "CARPETA"))
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--pendiente", nargs=3, action="append", default=[], metavar=("ESPACIO", "TIPO", "OBJETO"))
    parser.add_argument("--ejecutar-plan", type=Path)
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    if args.ejecutar_plan:
        if not args.confirmar or any((args.workspace, args.tenant, args.espacio, args.salida,
                                      args.csn, args.consumidores, args.pendiente)):
            parser.error("Para ejecutar, usa solo --ejecutar-plan y --confirmar.")
        try:
            print(json.dumps(ejecutar_plan(args.ejecutar_plan, args.confirmar), ensure_ascii=True))
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.exit(2, f"{error}\\n")
        return
    if not all((args.workspace, args.tenant, args.espacio, args.salida)) or args.confirmar:
        parser.error("Para auditar, indica workspace, tenant, espacio y --salida.")
    carpetas = {e: Path(p) for e, p in args.csn}
    if len(carpetas) != len(args.csn):
        parser.error("Indica una sola carpeta CSN por espacio.")
    try:
        resumen, filas = generar(args.workspace.resolve(), args.tenant, args.espacio, args.consumidores, carpetas, args.pendiente)
        guardar(args.salida, resumen, filas)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps({**resumen, "salida": str(args.salida)}, ensure_ascii=True))


if __name__ == "__main__":
    main()
