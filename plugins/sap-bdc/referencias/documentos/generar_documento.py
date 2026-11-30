# -*- coding: utf-8 -*-
"""Genera la documentación técnico-funcional de un modelo de SAP Datasphere en formato Inetum a partir de un
spec JSON (lo prepara el agente documentador-dsp). Los diagramas salen EDITABLES en Word.

Uso:  python generar_documento.py <spec.json> <salida.docx>
Después: powershell -ExecutionPolicy Bypass -File exportar_pdf.ps1 <salida.docx>   (índice + PDF)

Estructura del spec (todas las claves salvo 'titulo' son opcionales):
{
 "titulo": "...", "subtitulo": "...", "linea2": "Noviembre 2026 · Versión 1.0", "ref_pie": "Ref. ...",
 "tenant": "...", "espacios": ["..."], "fecha_csn": "AAAA-MM-DD",
 "resumen": ["párrafo", ...], "cifras": ["línea", ...],
 "diagramas": [{"titulo": "...", "texto": "...", "columnas": [[[id, texto, tipo, sub], ...], ...],
                "aristas": [[id_a, id_b], ...], "titulos": ["..."], "leyenda": ["tabla", ...], "pie": "..."}],
 "capas": [["capa", "objetos", "qué hace"], ...],
 "objetos": [{"nombre", "label", "tipo", "capa", "espacio", "semantica", "descripcion", "persistencia",
              "fuentes": [], "consumidores": [], "claves": [], "medidas": [], "filtros": [], "parametros": [],
              "logica": ["paso", ...]}],
 "buenas_practicas": [{"codigo", "estado", "objeto", "observacion", "recomendacion"}],
 "recomendaciones": ["..."], "no_comprobado": ["..."]
}
Estados de buenas prácticas: "cumple", "mejora", "critico", "nota", "no_comprobado".
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inetum_docx import DocInetum

ESTADO = {'cumple': 'Cumple', 'mejora': 'Mejorable', 'critico': 'Crítico', 'nota': 'Nota', 'no_comprobado': 'No comprobado'}


def _lst(v):
    return ', '.join(v) if isinstance(v, list) else (v or '')


def generar(spec, salida):
    s = spec
    doc = DocInetum(titulo=s['titulo'], subtitulo=s.get('subtitulo', ''), linea1='Equipo SAP BDC · Inetum',
                    linea2=s.get('linea2', ''), ref_pie=s.get('ref_pie', 'Ref. ' + s['titulo']))
    # 1. Resumen
    doc.h1('Resumen')
    for p in s.get('resumen', []):
        doc.p(p)
    if s.get('cifras'):
        doc.nota('En cifras', *s['cifras'])
    ctx = [['Tenant', s.get('tenant', '')], ['Espacios', _lst(s.get('espacios', []))],
           ['Definiciones leídas', s.get('fecha_csn', '')]]
    doc.tabla(['Contexto', 'Valor'], [c for c in ctx if c[1]], anchos=[3, 9])
    # 2. Arquitectura
    if s.get('diagramas') or s.get('capas'):
        doc.h1('Arquitectura del modelo')
        for dg in s.get('diagramas', []):
            if dg.get('titulo'):
                doc.h2(dg['titulo'])
            if dg.get('texto'):
                doc.p(dg['texto'])
            doc.diagrama(dg['columnas'], [tuple(a) for a in dg['aristas']], dg.get('titulos'), dg.get('leyenda'),
                         pie=dg.get('pie'))
        if s.get('diagramas'):
            doc.p('Los diagramas son formas de Word: se pueden mover, editar y ampliar (las flechas siguen a las cajas).')
        if s.get('capas'):
            doc.h2('Capas')
            doc.tabla(['Capa', 'Objetos', 'Qué hace'], s['capas'], anchos=[2.5, 4.5, 5])
    # 3. Objetos
    if s.get('objetos'):
        doc.h1('Objetos')
        for o in s['objetos']:
            doc.h2(o['nombre'] + (f" · {o['label']}" if o.get('label') else ''))
            if o.get('descripcion'):
                doc.p(o['descripcion'])
            filas = [['Tipo', o.get('tipo', '')], ['Capa', o.get('capa', '')], ['Espacio', o.get('espacio', '')],
                     ['Semantic usage', o.get('semantica', '')], ['Persistencia', o.get('persistencia', '')],
                     ['Fuentes', _lst(o.get('fuentes'))], ['Consumidores', _lst(o.get('consumidores'))],
                     ['Claves', _lst(o.get('claves'))], ['Medidas', _lst(o.get('medidas'))],
                     ['Filtros', _lst(o.get('filtros'))], ['Parámetros / variables', _lst(o.get('parametros'))]]
            doc.tabla(['Atributo', 'Valor'], [f for f in filas if f[1]], anchos=[3, 9])
            for paso in o.get('logica', []):
                doc.lista(paso)
    # 4. Buenas prácticas
    bp = s.get('buenas_practicas', [])
    if bp:
        doc.h1('Evaluación frente a las buenas prácticas de SAP')
        cuenta = {}
        for b in bp:
            cuenta[b['estado']] = cuenta.get(b['estado'], 0) + 1
        doc.p('Se evalúa el modelo con el checklist de buenas prácticas de modelado de SAP Datasphere del equipo '
              '(arquitectura por capas, semántica, rendimiento, consumo y seguridad, operación).')
        doc.nota('Resultado', ' · '.join(f'{n} {ESTADO.get(e, e).lower()}' for e, n in cuenta.items()))
        orden = {'critico': 0, 'mejora': 1, 'no_comprobado': 2, 'nota': 3, 'cumple': 4}
        filas = [[b['codigo'], ESTADO.get(b['estado'], b['estado']), b.get('objeto', ''), b.get('observacion', ''),
                  b.get('recomendacion', '')] for b in sorted(bp, key=lambda b: orden.get(b['estado'], 9))]
        doc.tabla(['Código', 'Estado', 'Objeto', 'Observación', 'Recomendación'], filas, anchos=[1.4, 1.8, 2.6, 4, 4])
    if s.get('recomendaciones'):
        doc.h1('Recomendaciones')
        for r in s['recomendaciones']:
            doc.lista(r)
    # 5. Alcance
    doc.h1('Alcance y limitaciones')
    doc.p('Documento generado a partir de las definiciones CSN exportadas con el CLI de SAP Datasphere (solo lectura). '
          'No se ha modificado nada en el tenant.')
    for n in s.get('no_comprobado', []):
        doc.lista(n)
    return doc.guardar(salida)


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1], encoding='utf-8'))
    print('Guardado:', generar(spec, sys.argv[2]))
