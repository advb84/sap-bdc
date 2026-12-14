# -*- coding: utf-8 -*-
"""Fuentes de datos de libros de SAP Analysis for Office (AFO), sin abrir Excel ni conectarse a ningún sistema.

AFO guarda en cada libro (.xlsx/.xlsm) una parte oculta xl/customProperty*.bin con un XML (UTF-16) <Application>.
De cada DataProvider se saca DataSourceInfo: Id (Datasphere: 'ESPACIO/OBJETO'; BW: nombre técnico de la query),
nombre, tipo (DwcDataset, Query…) y sistema; además, las variables y la fecha del último refresco.

Uso:  python fuentes_afo.py <carpeta_o_libro> [salida_sin_extensión]
Genera <salida>.json (detalle), <salida>.csv (una fila por libro y fuente, separador ;) y <salida>.md (resumen).
Por defecto, la salida es 'fuentes_afo' en el directorio actual. Recorre subcarpetas.
Los ficheros de OneDrive que solo están en la nube necesitan OneDrive en marcha (si no: 'cloud file provider').
"""
import argparse
import csv, json, os, re, shutil, tempfile, zipfile
from collections import defaultdict
import xml.etree.ElementTree as ET

NS = '{http://www.sap.com/ip/bi/pioneer/excel/application}'


def _origen(f):
    """Clasifica la fuente: Datasphere, BW, SAC u otro."""
    t, i, s = f['tipo'].lower(), f['id'], f['sistema'].upper()
    if t.startswith('dwc') or ('/' in i and not i.startswith('/')):
        return 'Datasphere'
    if t == 'query' or 'BW' in s:
        return 'BW'
    if 'SAC' in s or t.startswith('sac'):
        return 'SAC'
    return f['tipo'] or 'Otro'


def leer_libro(ruta):
    fila = dict(afo=False, fuentes=[], variables=[], refrescado='', error='')
    tmp = tempfile.mkdtemp()
    try:
        local = os.path.join(tmp, 'libro.zip')
        shutil.copyfile(ruta, local)  # copia: no bloquea el original y fuerza la descarga de OneDrive
        z = zipfile.ZipFile(local)
        variables = set()
        for n in z.namelist():
            if not re.match(r'xl/customProperty\d+\.bin$', n):
                continue
            try:
                s = z.read(n).decode('utf-16-le')
            except UnicodeDecodeError:
                continue
            if '<Application' not in s or '</Application>' not in s:
                continue
            fila['afo'] = True
            s = s[s.index('<Application'):s.rindex('</Application>') + len('</Application>')]
            root = ET.fromstring(s)
            fila['refrescado'] = root.findtext(f'.//{NS}LastRefreshed') or fila['refrescado']
            for v in root.iter(NS + 'Variable'):
                if v.get('name'):
                    variables.add(v.get('name'))
            for dp in root.iter(NS + 'DataProvider'):
                di = dp.find(NS + 'DataSourceInfo')
                if di is None:
                    continue
                si = di.find(NS + 'SystemInfo')
                f = dict(dp=dp.findtext(NS + 'Key') or '', id=(di.findtext(NS + 'Id') or '').strip(),
                         nombre=(di.findtext(NS + 'Name') or '').strip(), tipo=(di.findtext(NS + 'Type') or '').strip(),
                         sistema=((si.findtext(NS + 'SystemDescription') if si is not None else '') or
                                  (si.findtext(NS + 'SystemId') if si is not None else '') or '').strip())
                f['origen'] = _origen(f)
                if '/' in f['id'] and f['origen'] == 'Datasphere':
                    f['espacio'], f['objeto'] = f['id'].split('/', 1)
                else:
                    f['espacio'], f['objeto'] = '', f['id']
                if f not in fila['fuentes']:
                    fila['fuentes'].append(f)
        fila['variables'] = sorted(variables)
    except Exception as e:
        fila['error'] = str(e)[:200]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return fila


def main():
    parser = argparse.ArgumentParser(description="Inventario local de fuentes de libros AFO.")
    parser.add_argument("entrada")
    parser.add_argument("salida", nargs="?", default="fuentes_afo")
    parser.add_argument("--resumen", action="store_true", help="devuelve un resumen compacto en JSON")
    args = parser.parse_args()
    src, salida = args.entrada, args.salida
    rutas = []
    if os.path.isfile(src):
        rutas = [src]; base = os.path.dirname(src)
    else:
        base = src
        for raiz, _, fs in os.walk(src):
            rutas += [os.path.join(raiz, f) for f in fs
                      if f.lower().endswith(('.xlsx', '.xlsm')) and not f.startswith('~$')]
    res = []
    for r in sorted(rutas):
        fila = leer_libro(r)
        fila['libro'] = os.path.relpath(r, base)
        res.append(fila)
    json.dump(res, open(salida + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(salida + '.csv', 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(['Libro', 'Refrescado', 'DataProvider', 'Origen', 'Espacio', 'Objeto / query', 'Nombre', 'Tipo',
                    'Sistema', 'Variables'])
        for x in res:
            if not x['afo']:
                continue
            for f in x['fuentes']:
                w.writerow([x['libro'], x['refrescado'], f['dp'], f['origen'], f['espacio'], f['objeto'], f['nombre'],
                            f['tipo'], f['sistema'], ', '.join(x['variables'])])
    # resumen por fuente
    por_fuente = defaultdict(list)
    for x in res:
        for f in x['fuentes']:
            por_fuente[(f['origen'], f['espacio'], f['objeto'], f['nombre'])].append(x['libro'])
    afo = [x for x in res if x['afo']]
    md = [f'# Fuentes de los libros AFO', '',
          f'{len(res)} libros leídos · {len(afo)} con AFO · {len(por_fuente)} fuentes distintas · '
          f'{sum(1 for x in res if x["error"])} con error', '',
          '| Origen | Espacio | Objeto / query | Nombre | Libros |', '|---|---|---|---|---|']
    for (o, e, ob, n), ls in sorted(por_fuente.items(), key=lambda k: (k[0][0], k[0][1], k[0][2])):
        md.append(f'| {o} | {e} | `{ob}` | {n} | {len(ls)}: {", ".join(ls)} |')
    sin = [x['libro'] for x in res if not x['afo'] and not x['error']]
    if sin:
        md += ['', f'**Sin AFO ({len(sin)}):** ' + ', '.join(sin)]
    err = [f"{x['libro']} ({x['error']})" for x in res if x['error']]
    if err:
        md += ['', '**Con error:** ' + '; '.join(err)]
    open(salida + '.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    if args.resumen:
        por_origen = defaultdict(int)
        for origen, _, _, _ in por_fuente:
            por_origen[origen] += 1
        grupos = sorted(por_fuente.items(), key=lambda entrada: (-len(set(entrada[1])), entrada[0]))[:8]
        resumen = {
            "libros": len(res), "con_afo": len(afo), "sin_afo": len(sin), "con_error": len(err),
            "fuentes_distintas": len(por_fuente), "fuentes_por_origen": por_origen,
            "muestra_fuentes": [{"origen": o, "espacio": e, "objeto": ob, "nombre": n,
                                 "libros": len(set(libros)), "muestra_libros": sorted(set(libros))[:3]}
                                for (o, e, ob, n), libros in grupos],
            "detalle": os.path.abspath(salida),
        }
        print(json.dumps(resumen, ensure_ascii=True, separators=(",", ":")))
    else:
        print(f'{len(res)} libros, {len(afo)} con AFO, {len(por_fuente)} fuentes, {len(err)} con error')
        print('Salida:', os.path.abspath(salida) + '.json / .csv / .md')


if __name__ == '__main__':
    main()
