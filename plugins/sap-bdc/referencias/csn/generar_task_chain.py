import argparse
import re
from pathlib import Path
import json

from validar_csn import leer_json


def paso_snapshot(exportacion, nodo_id):
    """Copia un paso snapshot revisado de una cadena exportada."""
    cadenas = exportacion["taskchains"]
    if not isinstance(cadenas, dict) or len(cadenas) != 1:
        raise ValueError("la referencia debe contener una sola cadena")
    cadena = next(iter(cadenas.values()))
    if cadena.get("schemaVersion") != 2:
        raise ValueError("la referencia debe usar schemaVersion 2")
    nodos = [n for n in cadena["nodes"] if n.get("id") == nodo_id and n.get("type") == "TASK"]
    if len(nodos) != 1:
        raise ValueError("el ID debe identificar un único nodo de tipo TASK")
    identificador = nodos[0]["taskIdentifier"]
    if (set(identificador) != {"applicationId", "activity", "objectId"}
            or any(not isinstance(v, str) or not v.strip() for v in identificador.values())):
        raise ValueError("el identificador contiene campos ausentes o adicionales; requiere revisión")
    if identificador["applicationId"] in {"VIEWS", "REPLICATION_FLOWS", "TASK_CHAINS"}:
        raise ValueError("la referencia no corresponde a un paso de tabla remota")
    if set(nodos[0]) - {"id", "type", "taskIdentifier", "ignoreError"}:
        raise ValueError("el nodo tiene campos adicionales; requiere revisión")
    return identificador


def generar(nombre, etiqueta, vista, prerrequisitos):
    if not re.fullmatch(r"TC_[A-Z0-9]+_[A-Z0-9_]+", nombre):
        raise ValueError("el nombre debe seguir TC_<ÁREA>_<OBJETO>")
    if not etiqueta.strip() or not vista.strip():
        raise ValueError("la etiqueta y la vista de destino son obligatorias")
    destinos = [paso["objectId"] for paso in prerrequisitos]
    if len(destinos) != len(set(destinos)) or vista in destinos:
        raise ValueError("los objetos de la cadena deben ser distintos")

    nodos = [{"id": 0, "type": "START"}]
    enlaces = []

    def tarea(identificador):
        nodo_id = len(nodos)
        nodos.append({"id": nodo_id, "type": "TASK", "taskIdentifier": identificador,
                      "ignoreError": False})
        return nodo_id

    def enlazar(origen, destino, estado):
        enlaces.append({"id": len(enlaces),
                        "startNode": {"nodeId": origen, "statusRequired": estado},
                        "endNode": {"nodeId": destino}})

    for paso in prerrequisitos:
        enlazar(0, tarea(paso), "ANY")
    origen, estado = 0, "ANY"
    if len(prerrequisitos) == 1:
        origen, estado = 1, "COMPLETED"
    elif prerrequisitos:
        origen = len(nodos)
        nodos.append({"id": origen, "type": "AND"})
        for nodo_id in range(1, origen):
            enlazar(nodo_id, origen, "COMPLETED")
    enlazar(origen, tarea({"applicationId": "VIEWS", "activity": "PERSIST", "objectId": vista}),
            estado)
    return {"taskchains": {nombre: {"kind": "sap.dwc.taskChain", "@EndUserText.label": etiqueta,
                                    "nodes": nodos, "links": enlaces,
                                    "options": {"layout": "VERTICAL"}, "schemaVersion": 2}}}


def main():
    parser = argparse.ArgumentParser(description="Genera localmente una cadena de persistencia.")
    parser.add_argument("--nombre", required=True)
    parser.add_argument("--etiqueta", required=True)
    parser.add_argument("--vista", required=True, help="vista que se persiste al final")
    parser.add_argument("--flujo", action="append", default=[], help="flujo de réplica previo")
    parser.add_argument("--tabla-snapshot", action="append", default=[],
                        help="tabla remota cuyo modo snapshot ya se verificó")
    parser.add_argument("--referencia-snapshot", type=Path, help="CSN exportado y revisado")
    parser.add_argument("--nodo-snapshot", type=int, help="ID del paso snapshot en el CSN")
    parser.add_argument("--directorio", type=Path, default=Path("."))
    args = parser.parse_args()

    try:
        if bool(args.tabla_snapshot) != bool(args.referencia_snapshot and args.nodo_snapshot is not None):
            raise ValueError("las tablas snapshot requieren una referencia y el ID del paso")
        if not args.tabla_snapshot and (args.referencia_snapshot or args.nodo_snapshot is not None):
            raise ValueError("indica al menos una tabla para usar la referencia snapshot")
        if any(not nombre.strip() for nombre in args.flujo + args.tabla_snapshot):
            raise ValueError("los nombres de los objetos previos no pueden estar vacíos")
        pasos = [{"applicationId": "REPLICATION_FLOWS", "activity": "EXECUTE", "objectId": flujo}
                 for flujo in args.flujo]
        if args.tabla_snapshot:
            referencia = leer_json(args.referencia_snapshot.read_text(encoding="utf-8-sig"))
            patron = paso_snapshot(referencia, args.nodo_snapshot)
            pasos.extend(dict(patron, objectId=tabla) for tabla in args.tabla_snapshot)
        csn = generar(args.nombre, args.etiqueta, args.vista, pasos)
        destino = args.directorio / f"{args.nombre}.json"
        with destino.open("x", encoding="utf-8") as salida:
            json.dump(csn, salida, ensure_ascii=False, indent=2)
            salida.write("\n")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))
    print(destino)


if __name__ == "__main__":
    main()
