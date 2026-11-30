# Descarga (solo lectura, CLI read) un objeto y su linaje hacia arriba. Uso: descargar_linaje.py HOST ESPACIO SALIDA OBJ1 OBJ2...
import json, os, subprocess, sys
host, esp, out, raices = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
os.makedirs(out, exist_ok=True)
CLI = os.path.join(os.environ['APPDATA'], 'npm', 'datasphere.cmd')
TIPOS = ['views', 'analytic-models', 'local-tables', 'remote-tables', 'replication-flows']


def refs(n, acc, en_from=False):
    """Fuentes: 'ref' dentro de 'from' (incluye joins) y 'target' de asociaciones; para AM, cualquier 'dataEntity'/'key'."""
    if isinstance(n, dict):
        for k, v in n.items():
            if k == 'ref' and en_from and isinstance(v, list) and v and isinstance(v[0], str):
                acc.add(v[0])
            elif k == 'target' and isinstance(v, str) and '∞' not in v:
                acc.add(v)
            elif k == 'dataEntity' and isinstance(v, dict) and isinstance(v.get('key'), str):
                acc.add(v['key'])
            else:
                refs(v, acc, k in ('from', 'args') or (en_from and k in ('SELECT', 'SET', 'from', 'args')))
    elif isinstance(n, list):
        for v in n: refs(v, acc, en_from)
    return acc


hecho, pend, tipos = set(), list(raices), {}
while pend:
    o = pend.pop(0)
    if o in hecho: continue
    hecho.add(o)
    if os.path.exists(os.path.join(out, f'{o}.json')) and o not in raices:
        d = json.load(open(os.path.join(out, f'{o}.json'), encoding='utf-8'))
        f2 = set(); ds = d.get('definitions', {})
        if o in ds: refs(ds[o].get('query', {}), f2); refs(ds[o].get('elements', {}), f2)
        refs(d.get('businessLayerDefinitions', {}), f2)
        pend += [f for f in f2 if f not in hecho and f != o]; print('ya', o, sorted(f2), flush=True); continue
    sp, nombre = (o.split('.', 1) if '.' in o and o.split('.', 1)[0].isupper() and o.split('.', 1)[0] != o else (esp, o))
    for t in TIPOS:
        r = subprocess.run([CLI, 'objects', t, 'read', '--space', sp, '--technical-name', nombre, '--host', host],
                           capture_output=True, text=True, encoding='utf-8')
        if r.returncode == 0 and r.stdout.strip().startswith('{'):
            d = json.loads(r.stdout)
            json.dump(d, open(os.path.join(out, f'{nombre}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            tipos[nombre] = (sp, t)
            ds = d.get('definitions', {})
            fuentes = set()
            if nombre in ds:
                refs(ds[nombre].get('query', {}), fuentes)
                refs(ds[nombre].get('elements', {}), fuentes)
            if t == 'analytic-models':
                refs(d.get('businessLayerDefinitions', {}), fuentes)
            fuentes = {f for f in fuentes if f != nombre and not f.startswith(('$', '_')) and '∞' not in f and ' ' not in f}
            print(f'{sp}/{t}/{nombre} -> {sorted(fuentes)}', flush=True)
            pend += [f for f in fuentes if f not in hecho]
            break
    else:
        print(f'NO ENCONTRADO {o}: {r.stderr.strip()[:150]}', flush=True)
json.dump(tipos, open(os.path.join(out, '_tipos.json'), 'w'), indent=1)
