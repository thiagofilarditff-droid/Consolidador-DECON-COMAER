"""Blocos somente leitura do modelo, usados na prévia (capa, siglas, apresentação, base)."""
from __future__ import annotations

from functools import cache

from docx.oxml.ns import qn

from app.ingest.reader import paragraph_runs, table_from_xml
from app.model import Block, HeadingBlock, ParagraphBlock, Run
from app.modelo import body_children, load_modelo, paragraph_text, style_name


def _convert(doc, els, prefix: str) -> list[Block]:
    out: list[Block] = []
    for n, el in enumerate(els):
        bid = f"{prefix}-{n}"
        if el.tag == qn("w:tbl"):
            out.append(table_from_xml(el, bid))
        elif el.tag == qn("w:p"):
            runs = paragraph_runs(el)
            text = "".join(r.text for r in runs).strip()
            if not text:
                continue
            st = style_name(el, doc)
            if st.startswith("Heading ") and st[-1:].isdigit():
                out.append(HeadingBlock(id=bid, level=1 if st.endswith("1") else 2, text=text))
            elif st.startswith("toc") or st == "table of figures":
                continue
            else:
                out.append(ParagraphBlock(id=bid, runs=runs or [Run(text=text)]))
    return out


def _index(doc, kids, texto, *, startswith=False, heading1=False, start=0) -> int:
    for i in range(start, len(kids)):
        el = kids[i]
        if el.tag != qn("w:p"):
            continue
        if heading1 and style_name(el, doc) != "Heading 1":
            continue
        t = paragraph_text(el).strip()
        if (t.startswith(texto) if startswith else t == texto):
            return i
    raise ValueError(f"âncora não encontrada no modelo: {texto}")


@cache
def static_preview_blocks() -> dict[str, list[Block]]:
    doc = load_modelo()
    kids = body_children(doc)
    i_capa_fim = _index(doc, kids, "É permitida a reprodução", startswith=True)
    i_sig = _index(doc, kids, "LISTA DE SIGLAS", heading1=True)
    i_apr = _index(doc, kids, "APRESENTAÇÃO", heading1=True)
    i_dem = _index(doc, kids, "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS", heading1=True)
    i_base = _index(doc, kids, "Base de Preparação das Demonstrações", startswith=True, heading1=True)
    i_not = _index(doc, kids, "NOTAS EXPLICATIVAS", heading1=True, start=i_base)
    return {
        "capa": _convert(doc, kids[: i_capa_fim + 1], "capa"),
        "siglas": _convert(doc, kids[i_sig + 1: i_apr], "siglas"),
        "apresentacao": _convert(doc, kids[i_apr + 1: i_dem], "apresentacao"),
        "base_preparacao": _convert(doc, kids[i_base + 1: i_not], "base"),
    }
