"""Helpers de WordprocessingML. Nunca monta XML por concatenação de texto de usuário."""
from __future__ import annotations

import re
from copy import deepcopy

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

from app.model import Run

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


_INVALIDOS = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]")


def limpar(texto: str) -> str:
    """Remove caracteres que o XML 1.0 não admite (a quebra vertical \\v vira quebra de linha)."""
    return _INVALIDOS.sub("", texto.replace("\x0b", "\n"))


def el(tag: str, **attrs) -> etree._Element:
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn("w:" + k), str(v))
    return e


def sub(parent, tag: str, **attrs) -> etree._Element:
    e = el(tag, **attrs)
    parent.append(e)
    return e


def _apply_flags(rpr, bold: bool, italic: bool) -> None:
    for tag in ("w:b", "w:bCs", "w:i", "w:iCs"):
        for old in rpr.findall(qn(tag)):
            rpr.remove(old)
    # ordem do esquema: rStyle, rFonts, b, bCs, i, iCs, ...
    pos = 0
    for i, ch in enumerate(rpr):
        if ch.tag in (qn("w:rStyle"), qn("w:rFonts")):
            pos = i + 1
    new = []
    if bold:
        new += [el("w:b"), el("w:bCs")]
    if italic:
        new += [el("w:i"), el("w:iCs")]
    for k, e in enumerate(new):
        rpr.insert(pos + k, e)


def text_run(text: str, rpr_proto=None, *, bold: bool = False, italic: bool = False) -> etree._Element:
    r = el("w:r")
    rpr = deepcopy(rpr_proto) if rpr_proto is not None else el("w:rPr")
    _apply_flags(rpr, bold, italic)
    if len(rpr):
        r.append(rpr)
    t = sub(r, "w:t")
    t.text = limpar(text)
    t.set(XML_SPACE, "preserve")
    return r


def make_runs(runs: list[Run], rpr_proto=None) -> list[etree._Element]:
    out: list[etree._Element] = []
    for run in runs:
        partes = limpar(run.text).split("\n")
        for i, parte in enumerate(partes):
            if i > 0:
                br = el("w:r")
                if rpr_proto is not None:
                    br.append(deepcopy(rpr_proto))
                sub(br, "w:br")
                out.append(br)
            if parte:
                out.append(text_run(parte, rpr_proto, bold=run.bold, italic=run.italic))
    return out


def make_paragraph(runs: list[Run], ppr_proto=None, rpr_proto=None) -> etree._Element:
    p = el("w:p")
    if ppr_proto is not None:
        p.append(deepcopy(ppr_proto))
    for r in make_runs(runs, rpr_proto):
        p.append(r)
    return p


def add_bookmark(p, name: str, bid: int) -> None:
    start = el("w:bookmarkStart", id=bid, name=name)
    end = el("w:bookmarkEnd", id=bid)
    idx = 1 if len(p) and p[0].tag == qn("w:pPr") else 0
    p.insert(idx, start)
    p.append(end)


def hyperlink_anchor(anchor: str, children: list[etree._Element]) -> etree._Element:
    h = el("w:hyperlink", anchor=anchor, history=1)
    for c in children:
        h.append(c)
    return h


def fld_char(kind: str) -> etree._Element:
    r = el("w:r")
    sub(r, "w:fldChar", fldCharType=kind)
    return r


def instr_run(instr: str) -> etree._Element:
    r = el("w:r")
    t = sub(r, "w:instrText")
    t.text = f" {instr} "
    t.set(XML_SPACE, "preserve")
    return r


def field_runs(instr: str, cached: str) -> list[etree._Element]:
    cache = el("w:r")
    rpr = sub(cache, "w:rPr")
    sub(rpr, "w:noProof")
    t = sub(cache, "w:t")
    t.text = cached
    return [fld_char("begin"), instr_run(instr), fld_char("separate"), cache, fld_char("end")]


def replace_text_across_runs(p_el, pattern: re.Pattern, repl: str) -> int:
    count, pos = 0, 0
    while True:
        ts = list(p_el.iter(qn("w:t")))
        textos = [t.text or "" for t in ts]
        full = "".join(textos)
        m = pattern.search(full, pos)
        if not m:
            return count
        offs, a = [], 0
        for tx in textos:
            offs.append((a, a + len(tx)))
            a += len(tx)
        s, e = m.start(), m.end()
        i = next(k for k, (a0, b0) in enumerate(offs) if a0 <= s < b0 or (a0 == s == b0))
        j = next(k for k in range(i, len(ts)) if offs[k][0] < e <= offs[k][1] or offs[k][1] >= e)
        prefix = textos[i][: s - offs[i][0]]
        suffix = textos[j][e - offs[j][0]:]
        if i == j:
            ts[i].text = prefix + repl + suffix
        else:
            ts[i].text = prefix + repl
            for k in range(i + 1, j):
                ts[k].text = ""
            ts[j].text = suffix
        for k in range(i, j + 1):
            ts[k].set(XML_SPACE, "preserve")
        count += 1
        pos = s + len(repl)


PPR_ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr",
             "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap",
             "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid",
             "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
             "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange"]
RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike", "outline",
             "shadow", "emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing", "w",
             "kern", "position", "sz", "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign",
             "rtl", "cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath"]


def set_ordered(parent, child, order: list[str]) -> None:
    """Insere `child` em `parent` na posição que o esquema OOXML exige, substituindo um irmão de mesma tag."""
    nome = etree.QName(child).localname
    for velho in parent.findall(child.tag):
        parent.remove(velho)
    rank = order.index(nome)
    for i, irmao in enumerate(parent):
        outro = etree.QName(irmao).localname
        if outro in order and order.index(outro) > rank:
            parent.insert(i, child)
            return
    parent.append(child)


def get_or_add_ppr(p):
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = el("w:pPr")
        p.insert(0, ppr)
    return ppr


def get_or_add_rpr(r):
    rpr = r.find(qn("w:rPr"))
    if rpr is None:
        rpr = el("w:rPr")
        r.insert(0, rpr)
    return rpr
