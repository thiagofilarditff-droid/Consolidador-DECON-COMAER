"""Leitura de .docx: parágrafos (com runs) e tabelas, na ordem do corpo."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path

import docx
from docx.oxml.ns import qn

from app.model import Cell, Row, Run, TableBlock

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


@dataclass
class RawParagraph:
    text: str
    runs: list[Run]


@dataclass
class RawTable:
    block: TableBlock


def _flag(rpr, tag: str) -> bool:
    if rpr is None:
        return False
    el = rpr.find(qn(tag))
    if el is None:
        return False
    val = el.get(qn("w:val"))
    return val is None or val.lower() not in ("0", "false", "off")


def paragraph_runs(p_el) -> list[Run]:
    runs: list[Run] = []
    for r in p_el.iter(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        bold, italic = _flag(rpr, "w:b"), _flag(rpr, "w:i")
        buf = []
        for ch in r:
            if ch.tag == qn("w:t"):
                buf.append(ch.text or "")
            elif ch.tag == qn("w:br") and ch.get(qn("w:type")) in (None, "textWrapping"):
                buf.append("\n")
            elif ch.tag == qn("w:tab"):
                buf.append("\t")
        text = "".join(buf)
        if not text:
            continue
        if runs and runs[-1].bold == bold and runs[-1].italic == italic:
            runs[-1].text += text
        else:
            runs.append(Run(text=text, bold=bold, italic=italic))
    return runs


def _align(p_el) -> str:
    jc = p_el.find(qn("w:pPr") + "/" + qn("w:jc")) if p_el is not None else None
    v = jc.get(qn("w:val")) if jc is not None else None
    return {"right": "right", "end": "right", "center": "center"}.get(v, "left")


def _indent(p_el) -> int:
    if p_el is None:
        return 0
    ind = p_el.find(qn("w:pPr") + "/" + qn("w:ind"))
    if ind is None:
        return 0
    v = ind.get(qn("w:left")) or ind.get(qn("w:start")) or "0"
    try:
        return max(int(v), 0)
    except ValueError:
        return 0


def _cell(tc) -> Cell:
    ps = tc.findall(qn("w:p"))
    texts, bold, italic = [], False, False
    for p in ps:
        runs = paragraph_runs(p)
        texts.append("".join(r.text for r in runs))
        bold = bold or any(r.bold and r.text.strip() for r in runs)
        italic = italic or any(r.italic and r.text.strip() for r in runs)
    pr = tc.find(qn("w:tcPr"))
    span, vm = 1, None
    if pr is not None:
        gs = pr.find(qn("w:gridSpan"))
        if gs is not None:
            span = int(gs.get(qn("w:val"), "1"))
        v = pr.find(qn("w:vMerge"))
        if v is not None:
            vm = "restart" if v.get(qn("w:val")) == "restart" else "continue"
    first = ps[0] if ps else None
    return Cell(
        text="\n".join(texts), bold=bold, italic=italic,
        align=_align(first), indent=_indent(first), span=span, vmerge=vm,
    )


_NUM = re.compile(r"^\(?-?[\d.,]+\)?%?$|^[-—–]$")
_TOTAL = re.compile(r"^(TOTAL|Total|SUBTOTAL|Subtotal)\b|\([IVX]+\)\s*$")


def _fill(tc) -> str | None:
    shd = tc.find(qn("w:tcPr") + "/" + qn("w:shd"))
    f = shd.get(qn("w:fill")) if shd is not None else None
    return None if f in (None, "auto", "FFFFFF", "ffffff") else f


def infer_row_role(tr, idx: int, cells: list[Cell]) -> str:
    tcs = tr.findall(qn("w:tc"))
    if idx < 3 and any(_fill(tc) for tc in tcs):
        return "header"
    if cells and all(c.vmerge == "continue" for c in cells[:-1] or cells):
        return "header"  # continuação de cabeçalho mesclado verticalmente
    texts = [c.text.strip() for c in cells]
    if idx == 0 and not any(_NUM.match(t) for t in texts if t):
        return "header"
    first = cells[0].text.strip() if cells else ""
    if _TOTAL.search(first):
        return "total"
    letters = [ch for ch in first if ch.isalpha()]
    if len(letters) >= 4 and all(ch.isupper() for ch in letters):
        return "total"
    if cells and cells[0].bold and cells[0].indent == 0 and first and not cells[0].text.startswith(" "):
        return "total"
    return "body"


def table_from_xml(tbl, id: str) -> TableBlock:
    widths = [int(g.get(qn("w:w"), "0")) for g in tbl.findall(qn("w:tblGrid") + "/" + qn("w:gridCol"))]
    rows = []
    for idx, tr in enumerate(tbl.findall(qn("w:tr"))):
        cells = [_cell(tc) for tc in tr.findall(qn("w:tc"))]
        rows.append(Row(role=infer_row_role(tr, idx, cells), cells=cells))
    return TableBlock(id=id, widths=widths, rows=rows)


def read_docx(src: str | Path | bytes) -> list[RawParagraph | RawTable]:
    d = docx.Document(io.BytesIO(src) if isinstance(src, (bytes, bytearray)) else str(src))
    items: list[RawParagraph | RawTable] = []
    n = 0
    for el in d.element.body.iterchildren():
        if el.tag == qn("w:p"):
            runs = paragraph_runs(el)
            items.append(RawParagraph(text="".join(r.text for r in runs), runs=runs))
        elif el.tag == qn("w:tbl"):
            items.append(RawTable(block=table_from_xml(el, f"t{n}")))
            n += 1
    return items
