"""TableBlock -> <w:tbl>, reproduzindo a estrutura do modelo e aplicando a paleta."""
from __future__ import annotations

from typing import Literal

from lxml import etree

from app.export.ooxml import el, field_runs, make_runs, sub, text_run, add_bookmark
from app.export.paletas import Paleta
from app.model import UNIDADE, Cell, Run, TableBlock


def _scaled(widths: list[int], total: int) -> list[int]:
    soma = sum(widths) or 1
    out = [max(int(w * total / soma), 1) for w in widths]
    out[-1] += total - sum(out)
    return out


def _align(cell: Cell, col: int) -> str:
    if cell.align != "left":
        return cell.align
    return "left" if col == 0 else "right"


def _cell_rpr(bold: bool, italic: bool, color: str, size: int | None = None):
    rpr = el("w:rPr")
    sub(rpr, "w:rFonts", eastAsia="Times New Roman", cs="Times New Roman")
    if bold:
        sub(rpr, "w:b")
        sub(rpr, "w:bCs")
    if italic:
        sub(rpr, "w:i")
        sub(rpr, "w:iCs")
    sub(rpr, "w:color", val=color)
    if size:
        sub(rpr, "w:sz", val=size)
    sub(rpr, "w:szCs", val=size or 24)
    return rpr


def _tc(cell: Cell, col: int, width: int, *, kind: str, role: str, paleta: Paleta, keep_next: bool = False):
    tc = el("w:tc")
    pr = sub(tc, "w:tcPr")
    sub(pr, "w:tcW", w=width, type="dxa")
    if cell.span > 1:
        sub(pr, "w:gridSpan", val=cell.span)
    if cell.vmerge:
        v = sub(pr, "w:vMerge")
        if cell.vmerge == "restart":
            v.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val", "restart")
    borders = sub(pr, "w:tcBorders")
    if kind == "demo":
        for side in ("top", "left", "bottom", "right"):
            sub(borders, "w:" + side, val="none", sz=0, space=0, color="FFFFFF")
    else:
        for side in ("top", "left", "bottom", "right"):
            if side == "bottom" and role == "header":
                sub(borders, "w:bottom", val="single", sz=4, space=0, color=paleta.border_color)
            else:
                sub(borders, "w:" + side, val="nil")
    if role == "header":
        fill = paleta.demo_header_fill if kind == "demo" else paleta.note_header_fill
        sub(pr, "w:shd", val="clear", color="auto", fill=fill)
    elif role == "total" and paleta.total_fill:
        sub(pr, "w:shd", val="clear", color="auto", fill=paleta.total_fill)
    if kind == "demo":
        mar = sub(pr, "w:tcMar")
        for side, w in (("top", 20), ("left", 60), ("bottom", 20), ("right", 60)):
            sub(mar, "w:" + side, w=w, type="dxa")
    sub(pr, "w:vAlign", val="center")

    if role == "header":
        color = paleta.demo_header_text if kind == "demo" else paleta.note_header_text
        bold = True
    else:
        color, bold = "000000", cell.bold
    p = sub(tc, "w:p")
    ppr = sub(p, "w:pPr")
    if keep_next:
        sub(ppr, "w:keepNext")  # a última linha acompanha o "Fonte: SIAFI" que vem logo abaixo
    if kind == "demo":
        sub(ppr, "w:spacing", before=15, after=15, line=220, lineRule="auto")
    if cell.indent and col == 0:
        sub(ppr, "w:ind", left=cell.indent)
    jc = _align(cell, col)
    if jc != "left":
        sub(ppr, "w:jc", val=jc)
    for r in make_runs([Run(text=cell.text, bold=bold, italic=cell.italic)], _cell_rpr(False, False, color, 20 if kind == "demo" else None)):
        p.append(r)
    return tc


def render_table(t: TableBlock, paleta: Paleta, *, width_twips: int,
                 kind: Literal["demo", "nota"], bookmark_id: int | None = None) -> etree._Element:
    widths = _scaled(t.widths, width_twips)
    tbl = el("w:tbl")
    pr = sub(tbl, "w:tblPr")
    sub(pr, "w:tblW", w=width_twips, type="dxa")
    if kind == "demo":
        b = sub(pr, "w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            sub(b, "w:" + side, val="single", sz=4, space=0, color="auto")
    sub(pr, "w:tblLayout", type="fixed")
    if kind == "nota":
        mar = sub(pr, "w:tblCellMar")
        sub(mar, "w:left", w=70, type="dxa")
        sub(mar, "w:right", w=70, type="dxa")
    sub(pr, "w:tblLook", val="04A0", firstRow=1, lastRow=0, firstColumn=1, lastColumn=0, noHBand=0, noVBand=1)
    grid = sub(tbl, "w:tblGrid")
    for w in widths:
        sub(grid, "w:gridCol", w=w)

    if kind == "nota" and t.numero is not None:
        tr = sub(tbl, "w:tr")
        sub(sub(tr, "w:trPr"), "w:trHeight", val=74)
        n = len(widths)
        span = max(n - 1, 1)
        tc = sub(tr, "w:tc")
        tcpr = sub(tc, "w:tcPr")
        sub(tcpr, "w:tcW", w=sum(widths[:span]), type="dxa")
        if span > 1:
            sub(tcpr, "w:gridSpan", val=span)
        bd = sub(tcpr, "w:tcBorders")
        for side in ("top", "left", "bottom", "right"):
            sub(bd, "w:" + side, val="nil")
        sub(tcpr, "w:noWrap")
        sub(tcpr, "w:vAlign", val="bottom")
        p = sub(tc, "w:p")
        ppr_leg = sub(p, "w:pPr")
        sub(ppr_leg, "w:pStyle", val="Legenda")
        sub(ppr_leg, "w:spacing", before=240)  # 12 pt de respiro acima do título da tabela
        p.append(text_run("Tabela "))
        for r in field_runs("SEQ Tabela \\* ARABIC", str(t.numero)):
            p.append(r)
        p.append(text_run(f" — {t.caption}" if t.caption else ""))
        add_bookmark(p, f"_TocTab{t.numero:03d}", bookmark_id if bookmark_id is not None else 10000 + t.numero)
        if n > 1:
            tc2 = sub(tr, "w:tc")
            pr2 = sub(tc2, "w:tcPr")
            sub(pr2, "w:tcW", w=widths[-1], type="dxa")
            bd2 = sub(pr2, "w:tcBorders")
            for side in ("top", "left", "bottom", "right"):
                sub(bd2, "w:" + side, val="nil")
            sub(pr2, "w:noWrap")
            sub(pr2, "w:vAlign", val="bottom")
            p2 = sub(tc2, "w:p")
            sub(sub(p2, "w:pPr"), "w:jc", val="right")
            p2.append(text_run(UNIDADE))

    for r_i, row in enumerate(t.rows):
        tr = sub(tbl, "w:tr")
        trpr = sub(tr, "w:trPr")
        sub(trpr, "w:cantSplit")
        if row.role == "header":
            sub(trpr, "w:tblHeader")
        col = 0
        for cell in row.cells:
            span_w = sum(widths[col: col + cell.span]) or widths[-1]
            tr.append(_tc(cell, col, span_w, kind=kind, role=row.role, paleta=paleta,
                         keep_next=(kind == "demo" and r_i == len(t.rows) - 1)))
            col += cell.span
    return tbl


def render_fonte(text: str, ppr_proto=None) -> etree._Element:
    from app.export.ooxml import make_paragraph

    return make_paragraph([Run(text=text)], ppr_proto)
