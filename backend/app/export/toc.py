"""Sumário e Lista de Tabelas: reescrevem as entradas do modelo mantendo estilo e campos."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from docx.oxml.ns import qn

from app.export.ooxml import limpar


@dataclass
class TocEntry:
    level: int
    numero: str | None
    text: str
    anchor: str


def _hyperlink(p):
    return p.find(qn("w:hyperlink"))


def _set_pageref(h, anchor: str) -> None:
    h.set(qn("w:anchor"), anchor)
    for it in h.iter(qn("w:instrText")):
        it.text = f" PAGEREF {anchor} \\h "


def rewrite_toc_entry(proto, entry: TocEntry):
    p = deepcopy(proto)
    h = _hyperlink(p)
    ts = list(h.iter(qn("w:t")))  # [numero, título, página em cache]
    ts[0].text = f"{entry.numero}."
    ts[1].text = limpar(entry.text)
    ts[-1].text = ""
    _set_pageref(h, entry.anchor)
    return p


def build_toc(entries: list[TocEntry], proto1, proto2) -> list:
    return [rewrite_toc_entry(proto1 if e.level == 1 else proto2, e) for e in entries]


def build_lot(items: list[tuple[int, str, str]], proto_first, proto_rest) -> list:
    """items: (numero, legenda, âncora). O 1º parágrafo carrega a abertura do campo TOC."""
    out = []
    for k, (n, caption, anchor) in enumerate(items):
        p = deepcopy(proto_first if k == 0 else proto_rest)
        h = _hyperlink(p)
        ts = list(h.iter(qn("w:t")))
        ts[0].text = f"Tabela {n} — {limpar(caption)}" if caption else f"Tabela {n}"
        ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        if len(ts) > 2:
            run = ts[1].getparent()
            run.getparent().remove(run)
        ts[-1].text = ""
        _set_pageref(h, anchor)
        out.append(p)
    return out
