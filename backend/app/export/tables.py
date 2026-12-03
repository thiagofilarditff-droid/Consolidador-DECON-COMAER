"""TableBlock -> <w:tbl>, reproduzindo a estrutura do modelo e aplicando a paleta."""
from __future__ import annotations

import re
from typing import Literal

from docx.oxml.ns import qn
from lxml import etree

from app.export.ooxml import (
    RPR_ORDER, add_bookmark, el, field_runs, get_or_add_rpr, hyperlink_anchor, make_runs, set_ordered, sub, text_run,
)
from app.export.paletas import Paleta
from app.model import UNIDADE, Cell, Run, TableBlock


LARGURA_UNIDADE = 1700  # twips para "R$ milhares" em 11 pt sem quebrar
FIO_FINO = "D9DFEA"  # linha fina entre as linhas das tabelas das notas
TAM_TABELA = 22  # 11 pt (rubricas, valores e "R$ milhares"); o título da tabela continua em 12 pt
_NUMERICO = re.compile(r"^\(?-?[\d.,]+\)?%?$")
_TWIPS_POR_CARACTERE = 126  # dígito em negrito, 11 pt, Segoe UI (com folga)
_MARGENS = 160


def _largura_minima(t: TableBlock, ncols: int) -> list[int]:
    """Largura mínima de cada coluna para o maior número dela caber numa linha só."""
    maior = [0] * ncols
    for row in t.rows:
        col = 0
        for cell in row.cells:
            texto = cell.text.strip()
            if cell.span == 1 and col < ncols and _NUMERICO.match(texto):
                maior[col] = max(maior[col], len(texto))
            col += cell.span
    return [n * _TWIPS_POR_CARACTERE + _MARGENS if n else 0 for n in maior]


def ajustar_larguras(t: TableBlock, widths: list[int]) -> list[int]:
    """Alarga as colunas numéricas que ficariam pequenas, tirando o espaço das colunas de texto."""
    minimo = _largura_minima(t, len(widths))
    w = list(widths)
    falta = sum(max(m - x, 0) for m, x in zip(minimo, w))
    if not falta:
        return w
    folga = [max(x - max(m, 400), 0) for m, x in zip(minimo, w)]
    total_folga = sum(folga)
    if total_folga < falta:
        return w  # não há de onde tirar: mantém as larguras do modelo
    for i, (m, x) in enumerate(zip(minimo, w)):
        if x < m:
            w[i] = m
        else:
            w[i] = x - round(falta * folga[i] / total_folga)
    w[w.index(max(w))] += sum(widths) - sum(w)  # corrige arredondamento
    return w


def _scaled(widths: list[int], total: int) -> list[int]:
    soma = sum(widths) or 1
    out = [max(int(w * total / soma), 1) for w in widths]
    out[-1] += total - sum(out)
    return out


def _align(cell: Cell, col: int) -> str:
    if cell.align != "left":
        return cell.align
    return "left" if col == 0 else "right"


def _colunas_tinta(t: TableBlock) -> set[int]:
    """Colunas AH (%) e AV (%): recebem um fundo leve nas tabelas das notas."""
    for row in t.rows:
        if row.role != "header":
            continue
        cols, col = set(), 0
        for c in row.cells:
            if re.match(r"^A[HV]\b", c.text.strip()):
                cols.add(col)
            col += c.span
        if cols:
            return cols
    return set()


def _etiqueta(run, paleta: Paleta) -> None:
    """Texto branco em negrito sobre a faixa escura (etiqueta do título da tabela)."""
    rpr = get_or_add_rpr(run)
    set_ordered(rpr, el("w:b"), RPR_ORDER)
    set_ordered(rpr, el("w:bCs"), RPR_ORDER)
    set_ordered(rpr, el("w:color", val="FFFFFF"), RPR_ORDER)
    set_ordered(rpr, el("w:shd", val="clear", color="auto", fill=paleta.escuro), RPR_ORDER)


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
    sub(rpr, "w:sz", val=size or TAM_TABELA)
    sub(rpr, "w:szCs", val=size or TAM_TABELA)
    return rpr


def _tc(cell: Cell, col: int, width: int, *, kind: str, role: str, paleta: Paleta, keep_next: bool = False,
        anchors: dict[str, str] | None = None, ultima: bool = False, tint: bool = False):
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
    for side in ("top", "left", "bottom", "right"):
        if ultima and side == "top":  # última linha: linha simples em cima e regra dupla preta embaixo
            sub(borders, "w:top", val="single", sz=4, space=0, color=paleta.escuro)
        elif ultima and side == "bottom":
            sub(borders, "w:bottom", val="double", sz=6, space=0, color="000000")
        elif side == "bottom" and kind == "nota" and role != "header":
            sub(borders, "w:bottom", val="single", sz=4, space=0, color=FIO_FINO)
        elif kind == "demo":
            sub(borders, "w:" + side, val="none", sz=0, space=0, color="FFFFFF")
        else:
            sub(borders, "w:" + side, val="nil")
    if role == "header":
        fill = paleta.demo_header_fill if kind == "demo" else paleta.escuro
        sub(pr, "w:shd", val="clear", color="auto", fill=fill)
    elif tint and not ultima:
        sub(pr, "w:shd", val="clear", color="auto", fill=paleta.tinta)
    elif role == "total" and paleta.total_fill:
        sub(pr, "w:shd", val="clear", color="auto", fill=paleta.total_fill)
    if kind == "demo":
        mar = sub(pr, "w:tcMar")
        for side, w in (("top", 20), ("left", 60), ("bottom", 20), ("right", 60)):
            sub(mar, "w:" + side, w=w, type="dxa")
    sub(pr, "w:vAlign", val="center")

    if role == "header":
        color = paleta.demo_header_text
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
    runs = make_runs([Run(text=cell.text, bold=bold, italic=cell.italic)], _cell_rpr(False, False, color))
    if anchors and cell.link in anchors and cell.text.strip():
        for r in runs:  # número da nota: link para o título da nota (estilo Hyperlink: azul e sublinhado)
            rpr = r.find(qn("w:rPr"))
            for c in rpr.findall(qn("w:color")):
                rpr.remove(c)
            set_ordered(rpr, el("w:rStyle", val="Hyperlink"), RPR_ORDER)
        p.append(hyperlink_anchor(anchors[cell.link], runs))
    else:
        for r in runs:
            p.append(r)
    return tc


def render_table(t: TableBlock, paleta: Paleta, *, width_twips: int,
                 kind: Literal["demo", "nota"], bookmark_id: int | None = None,
                 anchors: dict[str, str] | None = None) -> etree._Element:
    widths = ajustar_larguras(t, _scaled(t.widths, width_twips))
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
        k = 1  # colunas ocupadas pela unidade: as necessárias para "R$ milhares" caber numa linha só
        while k < n - 1 and sum(widths[-k:]) < LARGURA_UNIDADE:
            k += 1
        span = max(n - k, 1)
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
        sub(ppr_leg, "w:jc", val="left")  # a justificação padrão esticaria o título quando ele quebra de linha
        etiqueta = [text_run("\u00a0Tabela\u00a0"), *field_runs("SEQ Tabela \\* ARABIC", str(t.numero)), text_run("\u00a0")]
        for r in etiqueta:  # "Tabela N" em etiqueta escura; o título da tabela segue em texto comum (12 pt)
            _etiqueta(r, paleta)
            p.append(r)
        p.append(text_run(f" — {t.caption}" if t.caption else ""))
        add_bookmark(p, f"_TocTab{t.numero:03d}", bookmark_id if bookmark_id is not None else 10000 + t.numero)
        if n > 1:
            tc2 = sub(tr, "w:tc")
            pr2 = sub(tc2, "w:tcPr")
            sub(pr2, "w:tcW", w=sum(widths[span:]), type="dxa")
            if n - span > 1:
                sub(pr2, "w:gridSpan", val=n - span)
            bd2 = sub(pr2, "w:tcBorders")
            for side in ("top", "left", "bottom", "right"):
                sub(bd2, "w:" + side, val="nil")
            sub(pr2, "w:noWrap")
            sub(pr2, "w:vAlign", val="bottom")
            p2 = sub(tc2, "w:p")
            sub(sub(p2, "w:pPr"), "w:jc", val="right")
            rpr_un = el("w:rPr")
            sub(rpr_un, "w:sz", val=TAM_TABELA)
            sub(rpr_un, "w:szCs", val=TAM_TABELA)
            p2.append(text_run(UNIDADE, rpr_un))

    # a linha "Fonte: …" que algumas tabelas trazem dentro da própria tabela (DMPL) não é a última linha de dados
    tinta = _colunas_tinta(t) if kind == "nota" else set()
    i_ultima = len(t.rows) - 1
    while i_ultima > 0 and t.rows[i_ultima].cells[0].text.strip().startswith("Fonte"):
        i_ultima -= 1
    for r_i, row in enumerate(t.rows):
        tr = sub(tbl, "w:tr")
        trpr = sub(tr, "w:trPr")
        sub(trpr, "w:cantSplit")
        if row.role == "header":
            sub(trpr, "w:tblHeader")
        col = 0
        for cell in row.cells:
            span_w = sum(widths[col: col + cell.span]) or widths[-1]
            tr.append(_tc(cell, col, span_w, kind=kind, role=row.role, paleta=paleta, anchors=anchors,
                         ultima=(r_i == i_ultima and row.role != "header"),
                         tint=(col in tinta and row.role != "header"),
                         keep_next=(kind == "demo" and r_i == len(t.rows) - 1)))
            col += cell.span
    return tbl


def render_fonte(text: str, ppr_proto=None) -> etree._Element:
    from app.export.ooxml import make_paragraph

    return make_paragraph([Run(text=text)], ppr_proto)
