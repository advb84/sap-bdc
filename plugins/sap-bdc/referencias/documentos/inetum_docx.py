# -*- coding: utf-8 -*-
"""Documentos Word con formato Inetum, generados sobre la guía del equipo como plantilla.

Conserva la portada, el índice (campo TOC), las cabeceras, los pies, los estilos y las fuentes incrustadas
de la plantilla; borra su cuerpo y escribe el contenido nuevo clonando sus párrafos y tablas.

Uso (copia este fichero o añade su carpeta a sys.path):
    from inetum_docx import DocInetum
    doc = DocInetum(titulo="Modelo de datos", subtitulo="Mapa de flujos e informes",
                    linea1="Equipo SAP BDC · Inetum", linea2="Noviembre 2026 · Versión 1.0",
                    ref_pie="Ref. Modelo de datos")
    doc.h1("Introducción"); doc.p("Texto con **negrita**."); doc.lista("Punto")
    doc.tabla(["Col A", "Col B"], [["1", "2"]], anchos=[3, 7])
    doc.nota("Importante", "Línea 1", "Línea 2"); doc.imagen("diagrama.png", ancho_cm=16, pie="Figura 1")
    doc.guardar("salida.docx")
Después, actualiza el índice y exporta a PDF con Word: exportar_pdf.ps1 <salida.docx> (en esta carpeta).

Necesita python-docx (pip install --user python-docx). Requisitos de la plantilla: estilos Ttulo1, Ttulo2,
Listanivel1; una tabla de varias filas (cabecera + fila) y otra de una fila (nota).
"""
import os, re, glob
from copy import deepcopy
from docx import Document
from docx.shared import Cm
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

W = lambda t: qn('w:' + t)
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'

PLANTILLAS = [
    r'C:\Claude\plugins\inetum-sap-bdc\guia\Guia_Puesta_en_Marcha_Claude_Code_Datasphere_v*.docx',
    os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'guia', 'Guia_Puesta_en_Marcha_*.docx'),
]


def plantilla_por_defecto():
    for patron in PLANTILLAS:
        encontrados = sorted(glob.glob(patron))
        if encontrados:
            return encontrados[-1]
    raise FileNotFoundError('No encuentro la guía de Inetum para usarla como plantilla; pasa plantilla=<ruta.docx>')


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


class DocInetum:
    def __init__(self, titulo, subtitulo='', linea1='Equipo SAP BDC · Inetum', linea2='',
                 ref_pie=None, plantilla=None):
        self.d = Document(plantilla or plantilla_por_defecto())
        body = self.d.element.body
        els = list(body.iterchildren())
        h1 = [e for e in els if _estilo(e) == 'Ttulo1']
        if not h1:
            raise ValueError('La plantilla no tiene párrafos con estilo Ttulo1')
        ini = els.index(h1[0])
        # Fin del cuerpo: el párrafo que lleva la última sección interna (contraportada) o el sectPr final.
        fin = len(els) - 1
        for i in range(len(els) - 1, ini, -1):
            if els[i].tag == W('p') and els[i].find('.//' + W('sectPr')) is not None:
                fin = i
                break
        cuerpo = els[ini:fin]
        # Plantillas de elementos
        self.t_h1 = deepcopy(h1[0])
        self.t_h2 = deepcopy(next(e for e in cuerpo if _estilo(e) == 'Ttulo2'))
        self.t_lista = deepcopy(next(e for e in cuerpo if _estilo(e) == 'Listanivel1'))
        normales = [e for e in cuerpo if _estilo(e) == '' and _texto(e).strip()]
        self.t_normal = deepcopy(next(e for e in normales if _fuente(e) != 'Consolas'))
        cod = [e for e in normales if _fuente(e) == 'Consolas']
        self.t_code = deepcopy(cod[0]) if cod else deepcopy(self.t_normal)
        self.t_vacio = deepcopy(next(e for e in cuerpo if _estilo(e) == '' and not _texto(e).strip()
                                     and e.find('.//' + W('drawing')) is None))
        tablas = [e for e in cuerpo if e.tag == W('tbl')]
        self.t_tabla = deepcopy(next(t for t in tablas if len(t.findall(W('tr'))) >= 3))
        self.t_nota = deepcopy(next(t for t in tablas if len(t.findall(W('tr'))) == 1))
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
        # El estilo Ttulo1 ya empieza página: quita los saltos de página manuales tras el índice
        # (en la plantilla dejan una página en blanco).
        for e in portada[-3:]:
            for br in list(e.iter(W('br'))):
                if br.get(W('type')) == 'page':
                    br.getparent().remove(br)
        if ref_pie:
            self._pie(ref_pie)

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

    def h1(self, t): return self._add(set_text(deepcopy(self.t_h1), t))
    def h2(self, t): return self._add(set_text(deepcopy(self.t_h2), t))
    def p(self, t): return self._add(set_text(deepcopy(self.t_normal), t))
    def lista(self, t): return self._add(set_text(deepcopy(self.t_lista), t))
    def code(self, t): return self._add(set_text(deepcopy(self.t_code), t))
    def vacio(self): return self._add(deepcopy(self.t_vacio))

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
        self._add(t)
        return self.vacio()

    def tabla(self, cabecera, filas, anchos=None):
        """cabecera: lista de textos; filas: lista de listas; anchos: proporciones por columna."""
        t = deepcopy(self.t_tabla)
        n = len(cabecera)
        grid = t.find(W('tblGrid'))
        total = sum(int(g.get(W('w'))) for g in grid.findall(W('gridCol')))
        anchos = anchos or [1] * n
        cols = [int(total * a / sum(anchos)) for a in anchos]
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
            tc_tpl = tcs[0]
            for tc in tcs:
                tr.remove(tc)
            for v, c in zip(valores, cols):
                tc = deepcopy(tc_tpl)
                tcw = tc.find(W('tcPr') + '/' + W('tcW'))
                if tcw is not None:
                    tcw.set(W('w'), str(c)); tcw.set(W('type'), 'dxa')
                gs = tc.find(W('tcPr') + '/' + W('gridSpan'))
                if gs is not None:
                    gs.getparent().remove(gs)
                ps = tc.findall(W('p'))
                for extra in ps[1:]:
                    tc.remove(extra)
                set_text(ps[0], str(v))
                tr.append(tc)
            return tr

        t.append(fila(tr_cab, cabecera))
        for f in filas:
            t.append(fila(tr_fila, f))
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
        r.append(etree.fromstring(lienzo(columnas, aristas, titulos, leyenda, ancho_cm, id_base=base)))
        p.append(r)
        self._add(p)
        if pie:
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
