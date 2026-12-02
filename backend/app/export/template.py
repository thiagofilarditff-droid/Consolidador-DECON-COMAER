"""Localização das âncoras no modelo (por texto e estilo, nunca por índice fixo)."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field

from docx.oxml.ns import qn

from app.modelo import body_children, paragraph_text, style_name


@dataclass
class Anchors:
    cover: list = field(default_factory=list)
    toc_notes: list = field(default_factory=list)       # entradas do sumário para as notas
    toc_proto1: object = None
    toc_proto2: object = None
    lot_entries: list = field(default_factory=list)     # parágrafos da lista de tabelas
    lot_proto_first: object = None
    lot_proto_rest: object = None
    demo_tables: list = field(default_factory=list)
    notes_heading: object = None
    notes_zone: list = field(default_factory=list)
    h1_ppr: object = None
    h2_ppr: object = None
    body_ppr: object = None
    body_rpr: object = None
    fonte_ppr: object = None
    fonte_rpr: object = None


def _first_rpr(p):
    r = p.find(qn("w:r"))
    rpr = r.find(qn("w:rPr")) if r is not None else None
    return deepcopy(rpr) if rpr is not None else None


def _ppr(p):
    ppr = p.find(qn("w:pPr"))
    return deepcopy(ppr) if ppr is not None else None


def locate(doc) -> Anchors:
    kids = body_children(doc)
    a = Anchors()

    # capa: do início até o parágrafo que encerra a primeira seção
    for el in kids:
        if el.tag == qn("w:p"):
            a.cover.append(el)
            if el.find(qn("w:pPr") + "/" + qn("w:sectPr")) is not None:
                break
        elif el.tag == qn("w:tbl"):
            a.cover.append(el)

    paras = [(i, el, style_name(el, doc)) for i, el in enumerate(kids) if el.tag == qn("w:p")]

    # sumário: entradas após "NOTAS EXPLICATIVAS"
    toc = [(i, el, st) for i, el, st in paras if st in ("toc 1", "toc 2")]
    idx_notas = next(k for k, (_, el, _) in enumerate(toc) if paragraph_text(el).startswith("NOTAS EXPLICATIVAS"))
    a.toc_notes = [el for _, el, _ in toc[idx_notas + 1:]]
    a.toc_proto1 = next(deepcopy(el) for _, el, st in toc[idx_notas + 1:] if st == "toc 1")
    a.toc_proto2 = next(deepcopy(el) for _, el, st in toc[idx_notas + 1:] if st == "toc 2")

    # lista de tabelas
    lot = [el for _, el, st in paras if st == "table of figures"]
    a.lot_entries = lot
    a.lot_proto_first, a.lot_proto_rest = deepcopy(lot[0]), deepcopy(lot[1])

    # zona das demonstrações
    from app.modelo import demo_tables
    a.demo_tables = demo_tables(doc)

    # zona das notas
    i_base = next(i for i, el, st in paras if st == "Heading 1" and paragraph_text(el).startswith("Base de Preparação"))
    i_notes = next(i for i, el, st in paras
                   if i > i_base and st == "Heading 1" and paragraph_text(el).strip() == "NOTAS EXPLICATIVAS")
    a.notes_heading = kids[i_notes]
    a.notes_zone = kids[i_notes + 1:]

    h1 = h2 = body = fonte = None
    for el in a.notes_zone:
        if el.tag != qn("w:p"):
            continue
        st, tx = style_name(el, doc), paragraph_text(el).strip()
        if st == "Heading 1" and h1 is None and tx:
            h1 = el
        elif st == "Heading 2" and h2 is None and tx:
            h2 = el
        elif st == "Normal" and tx.startswith("Fonte:") and fonte is None:
            fonte = el
        elif st == "Normal" and len(tx) > 80 and body is None:
            body = el
    assert h1 is not None and h2 is not None and body is not None, "protótipos das notas não encontrados"
    a.h1_ppr, a.h2_ppr = _ppr(h1), _ppr(h2)
    a.body_ppr, a.body_rpr = _ppr(body), _first_rpr(body)
    if fonte is not None:
        a.fonte_ppr, a.fonte_rpr = _ppr(fonte), _first_rpr(fonte)
    else:
        a.fonte_ppr, a.fonte_rpr = a.body_ppr, a.body_rpr
    return a
