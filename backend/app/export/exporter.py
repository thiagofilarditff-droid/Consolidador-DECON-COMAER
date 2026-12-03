"""Gera o .docx final a partir do projeto, usando assets/modelo.docx como base."""
from __future__ import annotations

import io
import re
from copy import deepcopy

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.parts.hdrftr import FooterPart, HeaderPart

from app.export.ooxml import (
    PPR_ORDER, RPR_ORDER, add_bookmark, el, get_or_add_ppr, get_or_add_rpr, make_paragraph,
    replace_text_across_runs, set_ordered, sub,
)
from app.export.paletas import PALETAS
from app.export.tables import render_fonte, render_table
from app.export.template import locate
from app.export.toc import TocEntry, build_lot, build_toc
from app.ingest.periodo import rotulo
from app.model import ORDEM_FONTES, Project, Run
from app.modelo import load_modelo
from app.numbering import renumber

# slot (índice na zona de demonstrações do modelo) -> fonte
SLOTS: dict[str, list[int]] = {"BP": [0, 1, 2, 3, 4], "DVP": [5], "BO": [6, 7, 8, 9], "BF": [10, 11], "DFC": [12]}
SLOT_DMPL = 13
_TRIM = re.compile(r"[1-4]º\s*Trimestre de \d{4}")


class ExportError(Exception):
    pass


def _grid_width(tbl) -> int:
    return sum(int(g.get(qn("w:w"), "0")) for g in tbl.findall(qn("w:tblGrid") + "/" + qn("w:gridCol"))) or 10000


def _is_empty_paragraph(e) -> bool:
    return (e.tag == qn("w:p") and not "".join(e.itertext()).strip()
            and e.find(".//" + qn("w:sectPr")) is None and e.find(".//" + qn("w:drawing")) is None
            and e.find(".//" + qn("w:br")) is None)


def _replace_slot(slot, new_tables: list) -> None:
    for t in new_tables:
        slot.addprevious(t)
    slot.getparent().remove(slot)


def _set_trimestre(doc, anchors, rot: str) -> None:
    for p in anchors.cover:
        for para in ([p] if p.tag == qn("w:p") else list(p.iter(qn("w:p")))):
            replace_text_across_runs(para, _TRIM, rot)
    for part in doc.part.package.iter_parts():
        if isinstance(part, (HeaderPart, FooterPart)):
            for para in part.element.iter(qn("w:p")):
                replace_text_across_runs(para, _TRIM, rot)


def _e_quebra_de_pagina(e) -> bool:
    return e.tag == qn("w:p") and any(b.get(qn("w:type")) == "page" for b in e.iter(qn("w:br"))) \
        and not "".join(e.itertext()).strip()


def _e_vazio_simples(e) -> bool:
    """Parágrafo sem nada: sem texto, seção, desenho, quebra, campo (ex.: fim do Sumário) nem marcador."""
    return (e.tag == qn("w:p") and not "".join(e.itertext()).strip() and e.find(".//" + qn("w:sectPr")) is None
            and e.find(".//" + qn("w:drawing")) is None and not _e_quebra_de_pagina(e)
            and e.find(".//" + qn("w:fldChar")) is None and e.find(".//" + qn("w:instrText")) is None
            and e.find(".//" + qn("w:bookmarkStart")) is None)


def _e_so_secao(e) -> bool:
    return (e.tag == qn("w:p") and e.find(qn("w:pPr") + "/" + qn("w:sectPr")) is not None
            and not "".join(e.itertext()).strip() and e.find(".//" + qn("w:drawing")) is None)


def _ajustar_quebras(doc) -> None:
    """Evita páginas em branco: remove o enchimento de parágrafos vazios que o modelo usa antes de cada quebra,
    troca quebras de página soltas por 'quebra antes' no parágrafo seguinte e encolhe os parágrafos que só
    carregam a quebra de seção (assim, nenhum deles pode cair sozinho numa página nova)."""
    from app.modelo import body_children

    kids = body_children(doc)
    for e in kids:
        if _e_quebra_de_pagina(e) or _e_so_secao(e):
            ant = e.getprevious()
            while ant is not None and _e_vazio_simples(ant):
                velho, ant = ant, ant.getprevious()
                velho.getparent().remove(velho)
    for e in kids:
        if _e_quebra_de_pagina(e):
            prox = e.getnext()
            if prox is None or prox.tag != qn("w:p"):
                continue
            set_ordered(get_or_add_ppr(prox), el("w:pageBreakBefore"), PPR_ORDER)
            for r in [r for r in e.findall(qn("w:r")) if r.find(qn("w:br")) is not None
                      and r.find(qn("w:br")).get(qn("w:type")) == "page"]:
                e.remove(r)
            if not [c for c in e if c.tag != qn("w:pPr")] and e.find(qn("w:pPr") + "/" + qn("w:sectPr")) is None:
                e.getparent().remove(e)  # sobrou um parágrafo vazio: sai também
            else:
                _encolher(e)
        elif _e_so_secao(e):
            _encolher(e)


def _fixar_altura_do_enchimento_da_capa(anchors) -> None:
    """A capa é diagramada com parágrafos vazios; com linha fixa (12,8 pt, um pouco menos que a da fonte original) a capa continua
    numa página só, qualquer que seja a fonte do texto."""
    for e in anchors.cover:
        if _e_vazio_simples(e):
            ppr = get_or_add_ppr(e)
            sp = ppr.find(qn("w:spacing"))
            if sp is None:
                sp = el("w:spacing")
                set_ordered(ppr, sp, PPR_ORDER)
            sp.set(qn("w:line"), "256")  # 12,8 pt: folga p/ o texto da capa ficar em 1 página
            sp.set(qn("w:lineRule"), "exact")


def _encolher(p) -> None:
    """Parágrafo que só carrega estrutura (campo ou quebra de seção): não ocupa linha."""
    ppr = get_or_add_ppr(p)
    set_ordered(ppr, el("w:spacing", before=0, after=0, line=20, lineRule="exact"), PPR_ORDER)
    rpr = el("w:rPr")
    sub(rpr, "w:sz", val=2)
    sub(rpr, "w:szCs", val=2)
    set_ordered(ppr, rpr, PPR_ORDER)


_FONTE = "Segoe UI"
_NAO_TROCAR = {"Cambria Math", "Symbol", "Wingdings", "Wingdings 2", "Wingdings 3", "Webdings"}


def _aplicar_fonte(raiz) -> None:
    for rf in raiz.iter(qn("w:rFonts")):
        if rf.get(qn("w:ascii")) in _NAO_TROCAR:
            continue
        for tema in ("asciiTheme", "hAnsiTheme"):
            if rf.get(qn("w:" + tema)) is not None:
                del rf.attrib[qn("w:" + tema)]
        if rf.get(qn("w:ascii")) is not None or rf.get(qn("w:hAnsi")) is not None or rf.getparent().getparent().tag == qn("w:docDefaults") \
                or rf.getparent().getparent().getparent() is not None and rf.getparent().getparent().getparent().tag == qn("w:docDefaults"):
            rf.set(qn("w:ascii"), _FONTE)
            rf.set(qn("w:hAnsi"), _FONTE)


def _fonte_para_segoe_ui(doc) -> None:
    padrao = doc.styles.element.find(qn("w:docDefaults") + "/" + qn("w:rPrDefault") + "/" + qn("w:rPr"))
    rf = padrao.find(qn("w:rFonts"))
    for a in list(rf.attrib):
        del rf.attrib[a]
    for a in ("ascii", "hAnsi", "cs"):
        rf.set(qn("w:" + a), _FONTE)
    rf.set(qn("w:eastAsia"), _FONTE)
    _aplicar_fonte(doc.element)
    _aplicar_fonte(doc.styles.element)
    for part in doc.part.package.iter_parts():
        if isinstance(part, (HeaderPart, FooterPart)):
            _aplicar_fonte(part.element)
    # faixa de tema (minor/major) também aponta para outra fonte: runs sem rFonts herdam do padrão acima


def _negrito(run, ligado: bool) -> None:
    rpr = get_or_add_rpr(run)
    italico = rpr.find(qn("w:i")) is not None
    from app.export.ooxml import _apply_flags
    _apply_flags(rpr, ligado, italico)


def _formatar_fonte_siafi(doc) -> None:
    """Linhas "Fonte: SIAFI…": 9 pt e só a palavra "Fonte" em negrito."""
    for p in doc.element.iter(qn("w:p")):
        if not "".join(t.text or "" for t in p.iter(qn("w:t"))).strip().startswith("Fonte: SIAFI"):
            continue
        runs = [r for r in p.findall(qn("w:r")) if r.find(qn("w:t")) is not None and (r.find(qn("w:t")).text or "").strip()]
        primeiro = runs[0]
        t = primeiro.find(qn("w:t"))
        xml_space = "{http://www.w3.org/XML/1998/namespace}space"
        brancos = len(t.text) - len(t.text.lstrip())
        if brancos:  # espaços antes de "Fonte" ficam num run à parte, sem negrito
            antes = deepcopy(primeiro)
            antes.find(qn("w:t")).text = t.text[:brancos]
            antes.find(qn("w:t")).set(xml_space, "preserve")
            t.text = t.text[brancos:]
            primeiro.addprevious(antes)
            _negrito(antes, False)
        if t.text.startswith("Fonte") and len(t.text) > len("Fonte"):
            resto = deepcopy(primeiro)
            resto.find(qn("w:t")).text = t.text[len("Fonte"):]
            resto.find(qn("w:t")).set(xml_space, "preserve")
            t.text = "Fonte"
            primeiro.addnext(resto)
            runs.insert(1, resto)
        for i, r in enumerate(runs):
            _negrito(r, i == 0)
        for r in p.findall(qn("w:r")):
            rpr = get_or_add_rpr(r)
            set_ordered(rpr, el("w:sz", val=18), RPR_ORDER)
            set_ordered(rpr, el("w:szCs", val=18), RPR_ORDER)


def _limpar_paginas_em_cache(doc) -> None:
    """Os números de página guardados nas entradas do modelo pertencem a outro documento; o Word os recalcula."""
    for h in doc.element.iter(qn("w:hyperlink")):
        if not any("PAGEREF" in (i.text or "") for i in h.iter(qn("w:instrText"))):
            continue
        depois_do_separador = False
        for r in h.findall(qn("w:r")):
            f = r.find(qn("w:fldChar"))
            if f is not None and f.get(qn("w:fldCharType")) == "separate":
                depois_do_separador = True
            elif depois_do_separador:
                for t in r.findall(qn("w:t")):
                    t.text = ""


def _remover_borda_da_pagina(doc) -> None:
    """O modelo traz uma moldura em volta de cada página; ela sai do documento final."""
    for sect in doc.element.iter(qn("w:sectPr")):
        for borda in sect.findall(qn("w:pgBorders")):
            sect.remove(borda)


def _update_fields_on_open(doc) -> None:
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is not None:
        return
    node = OxmlElement("w:updateFields")
    node.set(qn("w:val"), "true")
    for tag in ("w:hdrShapeDefaults", "w:footnotePr", "w:endnotePr", "w:compat", "w:docVars", "w:rsids"):
        ref = settings.find(qn(tag))
        if ref is not None:
            ref.addprevious(node)
            return
    settings.append(node)


def _linhas(runs: list[Run]) -> list[list[Run]]:
    """Divide o texto nas quebras de linha manuais: cada trecho vira um parágrafo. No Word, a linha que antecede
    uma quebra manual é esticada pela justificação (espaços enormes entre as palavras); fim de parágrafo não."""
    linhas: list[list[Run]] = [[]]
    for r in runs:
        for i, t in enumerate(r.text.split("\n")):
            if i:
                linhas.append([])
            if t:
                linhas[-1].append(Run(text=t, bold=r.bold, italic=r.italic))
    return linhas


def _marcar_campos_para_atualizar(doc) -> None:
    """Sumário e Lista de Tabelas: o Word recalcula (inclusive os números de página) ao abrir."""
    for p in doc.element.iter(qn("w:p")):
        instr = "".join(i.text or "" for i in p.iter(qn("w:instrText")))
        if "TOC \\o" in instr or "TOC \\h \\z \\c" in instr:
            for f in p.iter(qn("w:fldChar")):
                if f.get(qn("w:fldCharType")) == "begin":
                    f.set(qn("w:dirty"), "true")
                    break


def export_docx(project: Project) -> bytes:
    p = renumber(project)
    if p.periodo is None:
        raise ExportError("Período (trimestre) não definido")
    faltam = [t for t in ORDEM_FONTES if t not in p.fontes]
    if faltam:
        raise ExportError("Faltam arquivos: " + ", ".join(faltam))
    paleta = PALETAS[p.paleta]

    doc = load_modelo()
    A = locate(doc)

    _set_trimestre(doc, A, rotulo(p.periodo))

    # âncora (marcador) de cada título de nota, usada também pelos links da coluna NE das demonstrações
    blocos = [b for t in ORDEM_FONTES for b in p.fontes[t].notas] + list(p.dmpl_notas)
    ancoras = {b.id: f"_TocNota{n:03d}" for n, b in enumerate((b for b in blocos if b.kind == "heading"), 1)}
    # Os marcadores "_Toc…" são apagados pelo Word ao atualizar o Sumário: os links da coluna NE usam "_Ref…"
    ancoras_ne = {i: a.replace("_TocNota", "_RefNota") for i, a in ancoras.items()}

    # --- demonstrações: substitui cada slot do modelo ---
    slots = list(A.demo_tables)
    for tipo in ORDEM_FONTES:
        idxs = SLOTS[tipo]
        tabelas = p.fontes[tipo].demo_tables
        for k, slot_i in enumerate(idxs):
            slot = slots[slot_i]
            if k < len(tabelas):
                _replace_slot(slot, [render_table(tabelas[k], paleta, width_twips=_grid_width(slot), kind="demo", anchors=ancoras_ne)])
            else:  # slot excedente (BF: um quadro só): remove o slot e o parágrafo vazio entre os dois
                prev = slot.getprevious()
                while prev is not None and _is_empty_paragraph(prev):
                    nxt = prev.getprevious()
                    prev.getparent().remove(prev)
                    prev = nxt
                slot.getparent().remove(slot)
    dmpl = slots[SLOT_DMPL]
    _replace_slot(dmpl, [render_table(p.dmpl_tabela, paleta, width_twips=_grid_width(dmpl), kind="demo", anchors=ancoras_ne)])

    # --- notas: reescreve toda a zona após "NOTAS EXPLICATIVAS" ---
    for e in A.notes_zone:
        e.getparent().remove(e)
    h1_ppr, h2_ppr = deepcopy(A.h1_ppr), deepcopy(A.h2_ppr)
    for ppr, barra in ((h1_ppr, 36), (h2_ppr, 18)):
        set_ordered(ppr, el("w:spacing", before=240), PPR_ORDER)  # 12 pt de espaço acima do título da nota
        borda = el("w:pBdr")  # barra lateral na cor da paleta (mais fina nas subnotas)
        sub(borda, "w:left", val="single", sz=barra, space=4, color=paleta.escuro)
        set_ordered(ppr, borda, PPR_ORDER)
        marca = el("w:rPr")  # cor do número automático do título
        sub(marca, "w:color", val=paleta.escuro)
        set_ordered(ppr, marca, PPR_ORDER)
    rpr_titulo = el("w:rPr")
    sub(rpr_titulo, "w:color", val=paleta.escuro)
    cursor = A.notes_heading
    toc_entries: list[TocEntry] = []
    lot_items: list[tuple[int, str, str]] = []
    seq = 0
    largura_nota = 10486

    def put(e):
        nonlocal cursor
        cursor.addnext(e)
        cursor = e

    for b in blocos:
        if b.kind == "heading":
            seq += 1
            anchor = ancoras[b.id]
            para = make_paragraph([Run(text=b.text)], h1_ppr if b.level == 1 else h2_ppr, rpr_titulo)
            add_bookmark(para, anchor, 20000 + seq)
            add_bookmark(para, ancoras_ne[b.id], 30000 + seq)
            put(para)
            toc_entries.append(TocEntry(b.level, b.numero, b.text, anchor))
        elif b.kind == "paragraph":
            for linha in _linhas(b.runs):
                put(make_paragraph(linha, A.body_ppr, A.body_rpr))
        else:
            put(render_table(b, paleta, width_twips=largura_nota, kind="nota"))
            if b.fonte:
                put(render_fonte(b.fonte, A.fonte_ppr))
            put(make_paragraph([], A.body_ppr))
            lot_items.append((b.numero, b.caption or "", f"_TocTab{b.numero:03d}"))

    # --- sumário (entradas das notas) ---
    novos = build_toc(toc_entries, A.toc_proto1, A.toc_proto2)
    ref = A.toc_notes[0]
    for n in novos:
        ref.addprevious(n)
    for old in A.toc_notes:
        old.getparent().remove(old)

    # --- lista de tabelas ---
    novos = build_lot(lot_items, A.lot_proto_first, A.lot_proto_rest)
    ref = A.lot_entries[0]
    for n in novos:
        ref.addprevious(n)
    for old in A.lot_entries:
        old.getparent().remove(old)

    _fixar_altura_do_enchimento_da_capa(A)
    _ajustar_quebras(doc)
    _formatar_fonte_siafi(doc)
    _fonte_para_segoe_ui(doc)
    _remover_borda_da_pagina(doc)
    _limpar_paginas_em_cache(doc)
    _marcar_campos_para_atualizar(doc)
    _update_fields_on_open(doc)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
