# -*- coding: utf-8 -*-
"""Diagramas de flujo por capas EDITABLES en Word (lienzo de dibujo con formas y conectores nativos).

No es una imagen: cada caja es una forma de Word con su texto, y cada flecha es un conector acodado
pegado a sus cajas (si mueves una caja en Word, la flecha la sigue). Se puede cambiar texto, color,
tamaño, añadir o borrar cajas desde Word (Insertar > Formas, o copiar y pegar una caja).

Uso (normalmente a través de DocInetum.diagrama):
    columnas = [[('t1', '1TT_X', 'tabla', 'cabecera')], [('v1', '1VD_X', 'persistida', '')]]
    aristas = [('t1', 'v1')]
    xml = lienzo(columnas, aristas, titulos=['Origen', 'Vistas'], leyenda=['tabla', 'persistida'], id_base=100)
Cada nodo: (id, texto, tipo[, subtítulo]). Tipos en ESTILOS.
"""
from xml.sax.saxutils import escape

EMU_CM = 360000
NAVY, LIME, MAGENTA = '232D4B', 'E6F02A', 'E6007E'
GRIS_LINEA = '787F96'
# tipo: (relleno, borde, texto, texto_sub, etiqueta de leyenda)
ESTILOS = {
    'rf_delta':    ('CDEFD9', '2E7D50', NAVY, '5A6073', 'Replication flow (delta)'),
    'rf_hist':     ('DCE6F5', '5A6EA0', NAVY, '5A6073', 'Replication flow (carga única)'),
    'remota':      ('FFFFFF', '5A6EA0', NAVY, '5A6073', 'Tabla remota'),
    'tabla':       ('FFFFFF', '5A6EA0', NAVY, '5A6073', 'Tabla local'),
    'vista':       ('F3F4F7', '969CAA', NAVY, '5A6073', 'Vista'),
    'persistida':  (NAVY, NAVY, 'FFFFFF', 'D5D8E0', 'Vista persistida'),
    'dimension':   ('FFF3CD', 'C8A028', NAVY, '5A6073', 'Dimensión / texto'),
    'hecho':       ('F3F4F7', NAVY, NAVY, '5A6073', 'Fact'),
    'multicubo':   (NAVY, LIME, LIME, LIME, 'Fact núcleo / multicubo'),
    'modelo':      ('F6FABE', 'AAAF14', NAVY, '5A6073', 'Modelo analítico'),
    'dac':         ('FDE2E2', 'B4323C', NAVY, '5A6073', 'Data access control'),
    'consumo':     ('F6FABE', 'AAAF14', NAVY, '5A6073', 'Vista de consumo'),
    'informe':     ('FCE1F0', MAGENTA, NAVY, '5A6073', 'Informe / story'),
    'task_chain':  ('EEF0F4', '5A6073', NAVY, '5A6073', 'Task chain'),
}

NS = ('xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
      'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"')


def _cm(v):
    return int(round(v * EMU_CM))


def _lineas(texto, chars):
    """Parte un nombre técnico por '_' (y por espacios) para que quepa en 'chars' caracteres por línea."""
    if not texto:
        return []
    trozos, cur = [], ''
    for t in texto.replace('_', '_​').replace(' ', ' ​').split('​'):
        if len(cur) + len(t) <= chars or not cur:
            cur += t
        else:
            trozos.append(cur); cur = t
    if cur:
        trozos.append(cur)
    out = []
    for t in trozos:  # trozos sin separador más largos que la línea
        while len(t) > chars:
            out.append(t[:chars]); t = t[chars:]
        out.append(t)
    return out


def _run(texto, color, pt, negrita=False):
    b = '<w:b/>' if negrita else ''
    return (f'<w:r><w:rPr>{b}<w:color w:val="{color}"/><w:sz w:val="{int(pt * 2)}"/>'
            f'<w:szCs w:val="{int(pt * 2)}"/></w:rPr><w:t xml:space="preserve">{escape(texto)}</w:t></w:r>')


def _parrafo(runs):
    return ('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="216" w:lineRule="auto"/>'
            f'<w:jc w:val="center"/></w:pPr>{runs}</w:p>')


def _forma(sid, nombre, x, y, w, h, prst, relleno, borde, ancho_borde, parrafos='', ancla='ctr', sin_linea=False):
    linea = ('<a:ln><a:noFill/></a:ln>' if sin_linea else
             f'<a:ln w="{ancho_borde}"><a:solidFill><a:srgbClr val="{borde}"/></a:solidFill></a:ln>')
    fill = '<a:noFill/>' if relleno is None else f'<a:solidFill><a:srgbClr val="{relleno}"/></a:solidFill>'
    txbx = f'<wps:txbx><w:txbxContent>{parrafos}</w:txbxContent></wps:txbx>' if parrafos else ''
    return (f'<wps:wsp><wps:cNvPr id="{sid}" name="{escape(nombre)}"/><wps:cNvSpPr/>'
            f'<wps:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>{fill}{linea}</wps:spPr>{txbx}'
            f'<wps:bodyPr rot="0" vert="horz" wrap="square" lIns="36000" tIns="18000" rIns="36000" bIns="18000" '
            f'anchor="{ancla}" anchorCtr="0"><a:noAutofit/></wps:bodyPr></wps:wsp>')


def _conector(sid, a_id, a_idx, b_id, b_idx, p1, p2, prst='bentConnector3'):
    (x1, y1), (x2, y2) = p1, p2
    flip = ''
    if x2 < x1: flip += ' flipH="1"'
    if y2 < y1: flip += ' flipV="1"'
    return (f'<wps:wsp><wps:cNvPr id="{sid}" name="Conector {sid}"/>'
            f'<wps:cNvCnPr><a:stCxn id="{a_id}" idx="{a_idx}"/><a:endCxn id="{b_id}" idx="{b_idx}"/></wps:cNvCnPr>'
            f'<wps:spPr><a:xfrm{flip}><a:off x="{min(x1, x2)}" y="{min(y1, y2)}"/>'
            f'<a:ext cx="{abs(x2 - x1)}" cy="{abs(y2 - y1)}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>'
            f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{GRIS_LINEA}"/></a:solidFill>'
            f'<a:tailEnd type="triangle" w="med" len="med"/></a:ln></wps:spPr><wps:bodyPr/></wps:wsp>')


def lienzo(columnas, aristas, titulos=None, leyenda=None, ancho_cm=16.5, id_base=1000, pt=None):
    """Devuelve el XML <w:drawing> (inline) del diagrama, en una sola línea."""
    n = len(columnas)
    pt = pt or (7.5 if n <= 4 else 6.5)
    sep_x = 0.9 if n > 1 else 0
    bw = (ancho_cm - 0.2 - sep_x * (n - 1)) / n            # ancho de caja (cm)
    chars = max(8, int((bw - 0.3) / (pt * 0.0245)))       # caracteres por línea (Poppins SemiBold ≈ 0,7 em, con margen)
    lh_t, lh_s = pt * 0.056, (pt - 1) * 0.056               # alto de línea en cm (≈ 1,6 × cuerpo)
    sep_y, pad = 0.35, 0.3
    tit_lin = max((len(_lineas(t, int((bw - 0.1) / ((pt + 1) * 0.0245)))) for t in titulos), default=1) if titulos else 0
    tit_h = tit_lin * (pt + 1) * 0.056 + 0.15
    top = tit_h + 0.15 if titulos else 0.1
    cajas = {}
    for c in columnas:
        for nd in c:
            nid, txt, tipo = nd[0], nd[1], nd[2]
            sub = nd[3] if len(nd) > 3 else ''
            l1, l2 = _lineas(txt, chars), _lineas(sub, int(chars * pt / (pt - 1)))
            cajas[nid] = dict(txt=txt, sub=sub, tipo=tipo, h=max(0.9, pad + len(l1) * lh_t + len(l2) * lh_s))
    alt = [sum(cajas[nd[0]]['h'] for nd in c) + sep_y * (len(c) - 1) for c in columnas]
    H = max(alt) + top + 0.15
    # leyenda: filas que caben en el ancho
    filas_ley, fila, xw = [], [], 0.1
    for tipo in (leyenda or []):
        wt = len(ESTILOS[tipo][4]) * (pt - 0.5) * 0.0215 + 0.3
        if fila and xw + 0.6 + wt > ancho_cm:
            filas_ley.append(fila); fila, xw = [], 0.1
        fila.append((tipo, wt)); xw += 0.6 + wt + 0.25
    if fila:
        filas_ley.append(fila)
    ley_h = 0.55 * len(filas_ley) + 0.2 if leyenda else 0
    sid = id_base
    pos, ids, xml = {}, {}, []
    # títulos de columna
    for ci, c in enumerate(columnas):
        x = 0.1 + ci * (bw + sep_x)
        if titulos:
            sid += 1
            xml.append(_forma(sid, f'Título {titulos[ci]}', _cm(x), 0, _cm(bw), _cm(tit_h), 'rect', None, None, 0,
                              _parrafo(_run(titulos[ci], MAGENTA, pt + 1, True)), ancla='b', sin_linea=True))
        y = top + (max(alt) - alt[ci]) / 2
        for nd in c:
            cj = cajas[nd[0]]
            pos[nd[0]] = (x, y, bw, cj['h'], ci)
            y += cj['h'] + sep_y
    # cajas
    for nid, (x, y, w, h, _) in pos.items():
        cj = cajas[nid]
        relleno, borde, tc, ts = ESTILOS[cj['tipo']][:4]
        runs = _run(cj['txt'], tc, pt, True)
        par = _parrafo(runs)
        sub = cj['sub']
        if cj['tipo'] == 'persistida':
            sub_runs = _run('● ', LIME, pt - 1) + _run(sub or 'persistida', ts, pt - 1)
            par += _parrafo(sub_runs)
        elif sub:
            par += _parrafo(_run(sub, ts, pt - 1))
        sid += 1
        ids[nid] = sid
        xml.append(_forma(sid, nid, _cm(x), _cm(y), _cm(w), _cm(h), 'roundRect', relleno, borde, 19050, par))
    # conectores (sitios de roundRect: 0 arriba, 1 izquierda, 2 abajo, 3 derecha)
    for a, b in aristas:
        if a not in pos or b not in pos:
            continue
        xa, ya, wa, ha, ca = pos[a]
        xb, yb, wb, hb, cb = pos[b]
        sid += 1
        if cb > ca:
            p1, p2, ia, ib, prst = (xa + wa, ya + ha / 2), (xb, yb + hb / 2), 3, 1, 'bentConnector3'
        elif yb > ya:
            p1, p2, ia, ib, prst = (xa + wa / 2, ya + ha), (xb + wb / 2, yb), 2, 0, 'straightConnector1'
        else:
            p1, p2, ia, ib, prst = (xa + wa / 2, ya), (xb + wb / 2, yb + hb), 0, 2, 'straightConnector1'
        xml.append(_conector(sid, ids[a], ia, ids[b], ib, (_cm(p1[0]), _cm(p1[1])), (_cm(p2[0]), _cm(p2[1])), prst))
    # leyenda
    if leyenda:
      for k, fila in enumerate(filas_ley):
        x, y = 0.1, H + 0.15 + k * 0.55
        for tipo, wt in fila:
            relleno, borde = ESTILOS[tipo][:2]
            etiqueta = ESTILOS[tipo][4]
            sid += 1
            xml.append(_forma(sid, f'Leyenda {tipo}', _cm(x), _cm(y), _cm(0.55), _cm(0.38), 'roundRect', relleno, borde,
                              12700, _parrafo(_run('●', LIME, 5)) if tipo == 'persistida' else ''))
            sid += 1
            xml.append(_forma(sid, f'Leyenda texto {tipo}', _cm(x + 0.6), _cm(y - 0.06), _cm(wt), _cm(0.5), 'rect',
                              None, None, 0, _parrafo(_run(etiqueta, NAVY, pt - 0.5)), sin_linea=True))
            x += 0.6 + wt + 0.25
    W_, H_ = _cm(ancho_cm), _cm(H + ley_h)
    return (f'<w:drawing {NS}><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{W_}" cy="{H_}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{id_base}" name="Diagrama {id_base}"/><wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas">'
            f'<wpc:wpc><wpc:bg/><wpc:whole/>{"".join(xml)}</wpc:wpc></a:graphicData></a:graphic></wp:inline></w:drawing>')
