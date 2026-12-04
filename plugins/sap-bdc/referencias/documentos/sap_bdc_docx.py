# -*- coding: utf-8 -*-
"""Documentos Word con formato estándar, generados sobre la guía del equipo como plantilla.

Conserva la portada, el índice (campo TOC), las cabeceras, los pies, los estilos y las fuentes incrustadas
de la plantilla. Añade el informe al Word del cliente o lo inserta en el marcador, si existe.

Uso (copia este fichero o añade su carpeta a sys.path):
    from sap_bdc_docx import DocSapBdc
    doc = DocSapBdc(titulo="Modelo de datos", subtitulo="Mapa de flujos e informes",
                    linea1="Equipo SAP BDC", linea2="Noviembre 2026 · Versión 1.0",
                    ref_pie="Ref. Modelo de datos")
    doc.h1("Introducción"); doc.p("Texto con **negrita**."); doc.lista("Punto")
    doc.tabla(["Col A", "Col B"], [["1", "2"]], anchos=[3, 7])
    doc.nota("Importante", "Línea 1", "Línea 2"); doc.imagen("diagrama.png", ancho_cm=16, pie="Figura 1")
    doc.guardar("salida.docx")
Después, actualiza el índice y exporta a PDF con Word: exportar_pdf.ps1 <salida.docx> (en esta carpeta).

Necesita python-docx (pip install --user python-docx). Requisitos de la plantilla: estilos Ttulo1, Ttulo2,
Listanivel1; una tabla de varias filas (cabecera + fila) y otra de una fila (nota).
"""
import os, re
from copy import deepcopy
from pathlib import Path
from zipfile import BadZipFile
from docx.opc.exceptions import PackageNotFoundError
from docx import Document
from docx.shared import Cm
from docx.section import Section
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

W = lambda t: qn('w:' + t)
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'

def plantilla_por_defecto():
    return os.path.join(os.path.dirname(__file__), 'plantilla_sap_bdc.docx')


def _estilo(el):
    if el.tag != W('p'):
        return None
    s = el.find(W('pPr') + '/' + W('pStyle'))
    return s.get(W('val')) if s is not None else ''


def _texto(el):
    return ''.join(t.text or '' for t in el.iter(W('t')))


def _fuente(el):
    f = el.find('.//' + W('rFonts'))
    return f.get(W('ascii')) if f is not None else None


def set_text(p, text):
    """Reescribe el texto del párrafo; **x** = negrita. Conserva pPr y el formato del primer run."""
    rs = p.findall(W('r'))
    base = deepcopy(rs[0].find(W('rPr'))) if rs and rs[0].find(W('rPr')) is not None else None
    if base is not None:
        for b in (base.find(W('b')), base.find(W('bCs'))):
            if b is not None:
                base.remove(b)
    for r in list(p):
        if r.tag in (W('r'), W('hyperlink'), W('bookmarkStart'), W('bookmarkEnd')):
            p.remove(r)
    for i, seg in enumerate(re.split(r'\*\*', text)):
        if not seg:
            continue
        r = p.makeelement(W('r'), {})
        rpr = deepcopy(base) if base is not None else p.makeelement(W('rPr'), {})
        if i % 2 == 1:
            rpr.insert(0, rpr.makeelement(W('bCs'), {}))
            rpr.insert(0, rpr.makeelement(W('b'), {}))
        if len(rpr):
            r.append(rpr)
        t = r.makeelement(W('t'), {})
        t.text = seg
        t.set(XML_SPACE, 'preserve')
        r.append(t)
        p.append(r)
    return p


def ajustar_filas_tabla(tabla, *, cabecera=False):
    """Mantiene el estilo y calcula las alturas según el contenido generado."""
    flotante = tabla.tblPr.find(W('tblpPr'))
    if flotante is not None:
        tabla.tblPr.remove(flotante)

    for i, fila in enumerate(tabla.tr_lst):
        es_cabecera = cabecera and i == 0
        props_fila = fila.get_or_add_trPr()
        for prop in ('trHeight', 'tblHeader', 'cantSplit'):
            for nodo in props_fila.findall(W(prop)):
                props_fila.remove(nodo)
        altura = props_fila.get_or_add_trHeight()
        altura.set(W('val'), '0')
        altura.set(W('hRule'), 'auto')
        if es_cabecera:
            props_fila.append(props_fila.makeelement(W('tblHeader'), {}))
            props_fila.append(props_fila.makeelement(W('cantSplit'), {}))

        for celda in fila.tc_lst:
            v_align = celda.get_or_add_tcPr().get_or_add_vAlign()
            v_align.set(W('val'), 'top')
            for parrafo in celda.p_lst:
                props = parrafo.get_or_add_pPr()
                props.get_or_add_keepNext().val = es_cabecera
                props.get_or_add_keepLines().val = False
                props.get_or_add_pageBreakBefore().val = False
                props.get_or_add_jc().set(W('val'), 'left')
                espacio = props.get_or_add_spacing()
                espacio.attrib.clear()
                espacio.set(W('before'), '0')
                espacio.set(W('after'), '0')
                espacio.set(W('line'), '240')
                espacio.set(W('lineRule'), 'auto')


class DocSapBdc:
    def __init__(self, titulo, subtitulo='', linea1='Equipo SAP BDC', linea2='',
                 ref_pie=None, plantilla=None):
        if plantilla is not None:
            ruta = Path(plantilla)
            if ruta.suffix.lower() != '.docx' or not ruta.is_file():
                raise ValueError(f'La plantilla debe ser un archivo Word .docx existente: {ruta}')
            try:
                self.d = Document(ruta)
            except (BadZipFile, PackageNotFoundError, KeyError) as error:
                raise ValueError(f'No se pudo abrir la plantilla Word: {ruta}') from error
            if not any(p.text.strip() == '{{CONTENIDO_SAP_BDC}}' for p in self.d.paragraphs):
                try:
                    self._preparar_plantilla_estructurada(titulo, subtitulo, linea1, linea2, ref_pie)
                    return
                except StopIteration:
                    pass
            self._preparar_plantilla_cliente(titulo, subtitulo, linea2)
        else:
            self.d = Document(plantilla_por_defecto())
            self._preparar_plantilla_estructurada(titulo, subtitulo, linea1, linea2, ref_pie)
            self.iniciar_cuerpo_en_pagina = True

    def _preparar_plantilla_estructurada(self, titulo, subtitulo, linea1, linea2, ref_pie):
        body = self.d.element.body
        els = list(body.iterchildren())
        inicio = next(e for e in els if _estilo(e) == 'Ttulo1')
        ini = els.index(inicio)
        # Fin del cuerpo: el párrafo que lleva la última sección interna (contraportada) o el sectPr final.
        fin = len(els) - 1
        for i in range(len(els) - 1, ini, -1):
            if els[i].tag == W('p') and els[i].find('.//' + W('sectPr')) is not None:
                fin = i
                break
        cuerpo = els[ini:fin]
        # Plantillas de elementos
        self.t_h1 = deepcopy(inicio)
        self.t_h2 = deepcopy(next(e for e in cuerpo if _estilo(e) == 'Ttulo2'))
        self.t_lista = deepcopy(next(e for e in cuerpo if _estilo(e) == 'Listanivel1'))
        normales = [e for e in cuerpo if _estilo(e) == '' and _texto(e).strip()]
        self.t_normal = deepcopy(next(e for e in normales if _fuente(e) != 'Consolas'))
        cod = [e for e in normales if _fuente(e) == 'Consolas']
        self.t_code = deepcopy(cod[0]) if cod else deepcopy(self.t_normal)
        self.t_vacio = deepcopy(next(e for e in cuerpo if _estilo(e) == '' and not _texto(e).strip()
                                     and e.find('.//' + W('drawing')) is None))
        tablas = [e for e in cuerpo if e.tag == W('tbl')]
        tablas_datos = [t for t in tablas if len(t.findall(W('tr'))) >= 3]
        self.t_tabla = deepcopy(next((t for t in tablas_datos if t.find('.//' + W('drawing')) is None),
                                      next(iter(tablas_datos))))
        self.t_nota = deepcopy(next(t for t in tablas if len(t.findall(W('tr'))) == 1
                                     and len(t.findall('.//' + W('p'))) >= 2))
        for e in cuerpo:
            body.remove(e)
        self.ancla = els[fin]
        self.n_fig = 0
        self.n_diag = 0
        # Portada
        portada = els[:ini]
        tit = [e for e in portada if _estilo(e) == 'TtuloPORTADADOCUMENTO']
        sub = [e for e in portada if _estilo(e) == 'SubttutloPORTADADOCUMENTO']
        lin = [e for e in portada if _estilo(e) == 'SubttuloPORTADA02']
        if tit: set_text(tit[0], titulo)
        if sub: set_text(sub[0], subtitulo)
        if len(lin) > 0: set_text(lin[0], linea1)
        if len(lin) > 1: set_text(lin[1], linea2)
        if ref_pie:
            self._pie(ref_pie)
        self._preparar_flujo()

    def _preparar_plantilla_cliente(self, titulo, subtitulo, version):
        marcador = '{{CONTENIDO_SAP_BDC}}'
        parrafos = self.d.paragraphs
        anclas = [p for p in parrafos if p.text.strip() == marcador]
        if len(anclas) > 1 or (anclas and anclas[0]._p.find('.//' + W('sectPr')) is not None):
            raise ValueError(f'Usa {marcador} como máximo una vez, fuera de saltos de sección.')
        if anclas:
            self.ancla = anclas[0]._p
            anclas[0].clear()
        else:
            self.ancla = self.d.element.body.sectPr
        campos = {'{{TITULO}}': titulo, '{{SUBTITULO}}': subtitulo, '{{VERSION}}': version}
        for p in parrafos:
            campo = p.text.strip()
            if campo in campos and p.runs:
                p.runs[0].text = campos[campo]
                for run in p.runs[1:]:
                    run.text = ''

        for atributo, estilo in (
            ('t_h1', 'Heading 1'), ('t_h2', 'Heading 2'), ('t_lista', 'List Bullet'),
            ('t_normal', 'Normal'), ('t_code', 'Normal'), ('t_vacio', 'Normal'),
        ):
            parrafo = self.d.add_paragraph(style=estilo if estilo in self.d.styles else None)
            setattr(self, atributo, parrafo._p)
            parrafo._p.getparent().remove(parrafo._p)

        estilo_tabla = next((e for e in ('SAP BDC Tabla', 'Table Grid') if e in self.d.styles), None)
        for atributo, filas in (('t_tabla', 2), ('t_nota', 1)):
            tabla = self.d.add_table(rows=filas, cols=1, style=estilo_tabla)
            if atributo == 't_nota':
                tabla.cell(0, 0).add_paragraph()
            setattr(self, atributo, tabla._tbl)
            tabla._tbl.getparent().remove(tabla._tbl)

        self._preparar_flujo()

    def _preparar_flujo(self):
        self.iniciar_cuerpo_en_pagina = False
        for prototipo in (self.t_h1, self.t_h2, self.t_normal, self.t_lista, self.t_code):
            for salto in list(prototipo.iter(W('br'))):
                if salto.get(W('type')) in ('page', 'column'):
                    salto.getparent().remove(salto)
            for marca in list(prototipo.iter(W('lastRenderedPageBreak'))):
                marca.getparent().remove(marca)
            props = prototipo.get_or_add_pPr()
            seccion = props.find(W('sectPr'))
            if seccion is not None:
                props.remove(seccion)
            titulo = prototipo is self.t_h1 or prototipo is self.t_h2
            props.get_or_add_pageBreakBefore().val = False
            props.get_or_add_keepNext().val = titulo
            props.get_or_add_keepLines().val = titulo
            props.get_or_add_widowControl().val = True

        # El separador entre tablas es un párrafo nuevo, nunca un espacio de la plantilla.
        self.t_vacio.clear()
        props = self.t_vacio.get_or_add_pPr()
        props.get_or_add_pageBreakBefore().val = False
        props.get_or_add_keepNext().val = False
        props.get_or_add_keepLines().val = False
        espaciado = props.get_or_add_spacing()
        espaciado.set(W('before'), '0')
        espaciado.set(W('after'), '0')
        espaciado.set(W('line'), '240')
        espaciado.set(W('lineRule'), 'auto')

        # El área de la sección del informe puede diferir de la portada.
        finales = (p.find(W('pPr') + '/' + W('sectPr')) for p in self.ancla.itersiblings(W('p')))
        propiedades = next((f for f in finales if f is not None), self.d.element.body.sectPr)
        seccion_word = Section(propiedades, self.d.part)
        medidas = (seccion_word.page_width, seccion_word.left_margin, seccion_word.right_margin)
        if all(m is not None for m in medidas):
            ancho, izquierda, derecha = medidas
            self.ancho_contenido_cm = (ancho - izquierda - derecha) / Cm(1)
        self.n_fig = 0
        self.n_diag = 0

    # ---------- pie ----------
    def _pie(self, ref):
        partes = set()
        for s in self.d.sections:
            for hf in (s.footer, s.first_page_footer, s.even_page_footer):
                try:
                    partes.add(hf.part)
                except Exception:
                    pass
        for part in partes:
            for p in part.element.iter(W('p')):
                ts = list(p.iter(W('t')))
                # La fecha del pie es un campo: no se toca. Solo se cambia el texto desde "Ref." en adelante.
                for k, t in enumerate(ts):
                    if t.text and 'Ref.' in t.text:
                        t.text = t.text[:t.text.index('Ref.')] + ref
                        t.set(XML_SPACE, 'preserve')
                        for t2 in ts[k + 1:]:
                            t2.text = ''
                        break

    # ---------- bloques ----------
    def _add(self, el):
        self.ancla.addprevious(el)
        return el

    def h1(self, t):
        p = set_text(deepcopy(self.t_h1), t)
        if self.iniciar_cuerpo_en_pagina:
            p.get_or_add_pPr().get_or_add_pageBreakBefore().val = True
            self.iniciar_cuerpo_en_pagina = False
        return self._add(p)
    def h2(self, t): return self._add(set_text(deepcopy(self.t_h2), t))
    def p(self, t): return self._add(set_text(deepcopy(self.t_normal), t))
    def lista(self, t): return self._add(set_text(deepcopy(self.t_lista), t))
    def code(self, t): return self._add(set_text(deepcopy(self.t_code), t))
    def vacio(self):
        p = deepcopy(self.t_vacio)
        s = p.get_or_add_pPr().get_or_add_spacing()
        s.set(W('line'), '60')
        s.set(W('lineRule'), 'exact')
        return self._add(p)

    def salto(self):
        p = deepcopy(self.t_vacio)
        r = p.makeelement(W('r'), {})
        r.append(r.makeelement(W('br'), {W('type'): 'page'}))
        p.append(r)
        return self._add(p)

    def nota(self, titulo, *lineas):
        t = deepcopy(self.t_nota)
        ps = t.findall('.//' + W('p'))
        set_text(ps[0], titulo)
        for extra in ps[2:]:
            extra.getparent().remove(extra)
        set_text(ps[1], lineas[0] if lineas else '')
        prev = ps[1]
        for l in lineas[1:]:
            n = set_text(deepcopy(ps[1]), l)
            prev.addnext(n)
            prev = n
        ajustar_filas_tabla(t)
        self._add(t)
        return self.vacio()

    def tabla(self, cabecera, filas, anchos=None):
        """cabecera: lista de textos; filas: lista de listas; anchos: proporciones por columna."""
        t = deepcopy(self.t_tabla)
        n = len(cabecera)
        grid = t.find(W('tblGrid'))
        ancho_cliente = getattr(self, 'ancho_contenido_cm', None)
        total = Cm(ancho_cliente).twips if ancho_cliente else sum(
            int(g.get(W('w'))) for g in grid.findall(W('gridCol'))
        )
        anchos = anchos or [1] * n
        cols = [int(total * a / sum(anchos)) for a in anchos]
        cols[-1] += total - sum(cols)
        t.tblPr.get_or_add_tblLayout().set(W('type'), 'fixed')
        ancho_tabla = t.tblPr.find(W('tblW'))
        if ancho_tabla is not None:
            ancho_tabla.set(W('type'), 'dxa')
            ancho_tabla.set(W('w'), str(total))
        for g in list(grid):
            grid.remove(g)
        for c in cols:
            grid.append(grid.makeelement(W('gridCol'), {W('w'): str(c)}))
        trs = t.findall(W('tr'))
        tr_cab, tr_fila = trs[0], trs[1]
        for tr in trs:
            t.remove(tr)

        def fila(tpl, valores):
            tr = deepcopy(tpl)
            tcs = tr.findall(W('tc'))
            for tc in tcs:
                tr.remove(tc)
            for i, (v, c) in enumerate(zip(valores, cols)):
                tc = deepcopy(tcs[min(i, len(tcs) - 1)])
                tcw = tc.find(W('tcPr') + '/' + W('tcW'))
                if tcw is not None:
                    tcw.set(W('w'), str(c)); tcw.set(W('type'), 'dxa')
                for prop in ('gridSpan', 'vMerge', 'hMerge'):
                    combinacion = tc.find(W('tcPr') + '/' + W(prop))
                    if combinacion is not None:
                        combinacion.getparent().remove(combinacion)
                ps = tc.findall(W('p'))
                for extra in ps[1:]:
                    tc.remove(extra)
                set_text(ps[0], str(v))
                tr.append(tc)
            return tr

        t.append(fila(tr_cab, cabecera))
        for f in filas:
            t.append(fila(tr_fila, f))
        ajustar_filas_tabla(t, cabecera=True)
        self._add(t)
        return self.vacio()

    def imagen(self, ruta, ancho_cm=16, pie=None):
        p = deepcopy(self.t_vacio)
        for r in p.findall(W('r')):
            p.remove(r)
        ppr = p.find(W('pPr'))
        if ppr is None:
            ppr = p.makeelement(W('pPr'), {}); p.insert(0, ppr)
        jc = ppr.find(W('jc'))
        if jc is None:
            jc = ppr.makeelement(W('jc'), {}); ppr.append(jc)
        jc.set(W('val'), 'center')
        self._add(p)
        Paragraph(p, self.d._body).add_run().add_picture(ruta, width=Cm(ancho_cm))
        if pie:
            p.get_or_add_pPr().get_or_add_keepNext().val = True
            self.n_fig += 1
            c = set_text(deepcopy(self.t_normal), f'Figura {self.n_fig}. {pie}')
            cppr = c.find(W('pPr'))
            if cppr is None:
                cppr = c.makeelement(W('pPr'), {}); c.insert(0, cppr)
            cj = cppr.makeelement(W('jc'), {W('val'): 'center'}); cppr.append(cj)
            for r in c.findall(W('r')):
                rpr = r.find(W('rPr'))
                if rpr is None:
                    rpr = r.makeelement(W('rPr'), {}); r.insert(0, rpr)
                rpr.append(rpr.makeelement(W('i'), {}))
                rpr.append(rpr.makeelement(W('sz'), {W('val'): '16'}))
            self._add(c)
        return p

    def diagrama(self, columnas, aristas, titulos=None, leyenda=None, ancho_cm=16.5, pie=None):
        """Diagrama de flujo por capas EDITABLE en Word (formas y conectores nativos; ver diagrama_word.py)."""
        import sys
        from lxml import etree
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from diagrama_word import lienzo
        ids = [int(e.get('id')) for e in self.d.element.body.iter(qn('wp:docPr')) if (e.get('id') or '').isdigit()]
        base = max(ids + [self.n_diag * 1000]) + 1000
        self.n_diag = base // 1000
        p = deepcopy(self.t_vacio)
        for r in p.findall(W('r')):
            p.remove(r)
        ppr = p.find(W('pPr'))
        if ppr is None:
            ppr = p.makeelement(W('pPr'), {}); p.insert(0, ppr)
        jc = ppr.find(W('jc'))
        if jc is None:
            jc = ppr.makeelement(W('jc'), {}); ppr.append(jc)
        jc.set(W('val'), 'center')
        r = p.makeelement(W('r'), {})
        ancho_cm = min(ancho_cm, getattr(self, 'ancho_contenido_cm', ancho_cm))
        r.append(etree.fromstring(lienzo(columnas, aristas, titulos, leyenda, ancho_cm, id_base=base)))
        p.append(r)
        self._add(p)
        if pie:
            p.get_or_add_pPr().get_or_add_keepNext().val = True
            self.n_fig += 1
            c = set_text(deepcopy(self.t_normal), f'Figura {self.n_fig}. {pie}')
            cppr = c.find(W('pPr'))
            if cppr is None:
                cppr = c.makeelement(W('pPr'), {}); c.insert(0, cppr)
            cppr.append(cppr.makeelement(W('jc'), {W('val'): 'center'}))
            for rr in c.findall(W('r')):
                rpr = rr.find(W('rPr'))
                if rpr is None:
                    rpr = rr.makeelement(W('rPr'), {}); rr.insert(0, rpr)
                rpr.append(rpr.makeelement(W('i'), {}))
                rpr.append(rpr.makeelement(W('sz'), {W('val'): '16'}))
            self._add(c)
        return p

    def guardar(self, ruta):
        self.d.core_properties.title = ''
        self.d.save(ruta)
        return ruta
