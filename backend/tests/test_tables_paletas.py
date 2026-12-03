import re

import docx
import pytest
from lxml import etree

from app.export.ooxml import make_paragraph, make_runs, replace_text_across_runs
from app.export.paletas import PALETAS
from app.export.tables import render_table
from app.model import Run

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}


def xp(el, path):
    return etree.XPath(path, namespaces=NS)(el)


def txt(el):
    return "".join(xp(el, ".//w:t/text()"))


def xml(el):
    return etree.tostring(el, encoding="unicode")


def texto(el):
    return "".join(xp(el, ".//w:t/text()"))


def test_make_runs_escapa_e_quebra_linha():
    p = make_paragraph([Run(text="a & b <c>\nlinha2")])
    s = xml(p)
    assert "a &amp; b &lt;c&gt;" in s and "linha2" in s
    assert len(xp(p, ".//w:br")) == 1
    assert s.startswith("<w:p ")  # prefixo w: preservado
    d = docx.Document()
    d.element.body.insert(0, p)
    assert "a & b <c>" in d.paragraphs[0].text


def test_replace_text_across_runs():
    p = etree.fromstring(
        f'<w:p xmlns:w="{W}"><w:r><w:t>3</w:t></w:r><w:r><w:t>º Trimes</w:t></w:r>'
        f'<w:r><w:t>tre de 2026</w:t></w:r></w:p>')
    n = replace_text_across_runs(p, re.compile(r"[1-4]º Trimestre de \d{4}"), "4º Trimestre de 2026")
    assert n == 1 and texto(p) == "4º Trimestre de 2026"


@pytest.fixture(scope="module")
def tab_nota(project_completo):
    return next(b for b in project_completo.fontes["BP"].notas if b.kind == "table")


@pytest.fixture(scope="module")
def tab_demo(project_completo):
    return project_completo.fontes["BP"].demo_tables[0]


def test_tabela_nota_legenda_e_cabecalho(tab_nota):
    el = render_table(tab_nota, PALETAS["azul"], width_twips=10486, kind="nota")
    rows = xp(el, "./w:tr")
    legenda = " ".join(texto(rows[0]).replace("\u00a0", " ").split())
    assert legenda.startswith("Tabela 1 — Caixa e Equivalentes de Caixa – Composição")
    assert "SEQ Tabela" in "".join(xp(rows[0], ".//w:instrText/text()"))
    assert xp(rows[0], ".//w:bookmarkStart/@w:name") == ["_TocTab001"]
    assert texto(rows[0]).endswith("R$ milhares")
    assert set(xp(rows[1], ".//w:shd/@w:fill")) == {PALETAS["azul"].escuro}
    assert set(xp(rows[1], ".//w:rPr/w:color/@w:val")) == {"FFFFFF"}


@pytest.mark.parametrize("pid", ["azul", "verde", "grafite"])
def test_cor_do_cabecalho_demo_por_paleta(tab_demo, pid):
    el = render_table(tab_demo, PALETAS[pid], width_twips=10000, kind="demo")
    fills = set(xp(el, "./w:tr[1]//w:shd/@w:fill"))
    assert fills == {PALETAS[pid].demo_header_fill}


def test_cores_de_origem_sao_descartadas(tab_demo, tab_nota):
    for t, kind in ((tab_demo, "demo"), (tab_nota, "nota")):
        s = xml(render_table(t, PALETAS["verde"], width_twips=10000, kind=kind))
        for cor in ("285F98", "305496", "DEEAF6", "DBE8F5", "DAE9F8"):
            assert cor not in s


def test_texto_do_usuario_nao_quebra_xml(tab_nota):
    t = tab_nota.model_copy(deep=True)
    t.rows[1].cells[0].text = 'a & b <x> "q"\nlinha'
    el = render_table(t, PALETAS["azul"], width_twips=10000, kind="nota")
    etree.fromstring(etree.tostring(el))  # reparse ok
    assert 'a & b <x> "q"' in texto(xp(el, "./w:tr")[2])


def test_tabelas_com_11pt_e_titulo_em_12pt(tab_demo, tab_nota):
    demo = render_table(tab_demo, PALETAS["azul"], width_twips=10488, kind="demo")
    assert set(xp(demo, ".//w:r/w:rPr/w:sz/@w:val")) == {"22"}
    assert set(xp(demo, ".//w:r/w:rPr/w:szCs/@w:val")) == {"22"}
    nota = render_table(tab_nota, PALETAS["azul"], width_twips=10486, kind="nota")
    linhas = xp(nota, "./w:tr")
    assert set(xp(linhas[0], ".//w:r/w:rPr/w:sz/@w:val")) == {"22"}        # só a unidade "R$ milhares"
    assert xp(linhas[0], ".//w:tc[1]//w:r/w:rPr/w:sz") == []               # o título "Tabela N — …" fica em 12 pt
    assert set(xp(nota, "./w:tr[position()>1]//w:r/w:rPr/w:sz/@w:val")) == {"22"}


def test_colunas_numericas_comportam_o_maior_numero_em_11pt():
    from app.export.tables import ajustar_larguras
    from app.model import Cell, Row, TableBlock
    def cel(t): return Cell(text=t)
    t = TableBlock(id="x", widths=[6713, 839, 1468, 1468], rows=[
        Row(role="body", cells=[cel("Ativo Não Circulante"), cel(""), cel("206.510.184"), cel("210.380.619")])])
    w = ajustar_larguras(t, [6713, 839, 1468, 1468])
    assert sum(w) == 10488 and w[2] >= 11 * 126 + 160 and w[3] >= 11 * 126 + 160
    assert w[0] < 6713  # a diferença sai da coluna de texto


def test_ultima_linha_da_demonstracao_fica_junto_da_fonte(tab_demo):
    demo = render_table(tab_demo, PALETAS["azul"], width_twips=10488, kind="demo")
    linhas = xp(demo, "./w:tr")
    assert all(xp(p, "./w:pPr/w:keepNext") for p in xp(linhas[-1], ".//w:p"))
    assert not xp(linhas[0], ".//w:p/w:pPr/w:keepNext")
    assert set(xp(demo, ".//w:tcMar/w:top/@w:w")) == {"20"}


def _bordas(tc):
    return {lado: (xp(tc, f"./w:tcPr/w:tcBorders/w:{lado}/@w:val") or [None])[0] for lado in ("top", "bottom")}


@pytest.mark.parametrize("kind", ["demo", "nota"])
def test_ultima_linha_com_linha_em_cima_e_regra_dupla_preta_embaixo(tab_demo, tab_nota, kind):
    t = tab_demo if kind == "demo" else tab_nota
    el = render_table(t, PALETAS["verde"], width_twips=10486, kind=kind)
    linhas = xp(el, "./w:tr")
    for tc in xp(linhas[-1], "./w:tc"):
        assert _bordas(tc) == {"top": "single", "bottom": "double"}
        assert xp(tc, "./w:tcPr/w:tcBorders/w:top/@w:color") == [PALETAS["verde"].escuro]
        assert xp(tc, "./w:tcPr/w:tcBorders/w:bottom/@w:color") == ["000000"]
    for tr in linhas[2:-1]:  # linhas do meio não ganham a regra dupla
        assert all(b["bottom"] != "double" for b in map(_bordas, xp(tr, "./w:tc")))


def test_borda_vai_na_ultima_linha_de_dados_e_nao_na_linha_fonte_da_dmpl(project_completo):
    t = project_completo.dmpl_tabela
    assert t.rows[-1].cells[0].text.startswith("Fonte")
    el = render_table(t, PALETAS["azul"], width_twips=10488, kind="demo")
    linhas = xp(el, "./w:tr")
    assert all(_bordas(tc)["bottom"] == "double" for tc in xp(linhas[-2], "./w:tc"))
    assert all(_bordas(tc)["bottom"] != "double" for tc in xp(linhas[-1], "./w:tc"))


def test_unidade_r_milhares_nao_quebra_em_coluna_estreita(tab_nota):
    from app.model import Cell, Row, TableBlock
    t = TableBlock(id="x", caption="Teste", numero=3, widths=[4000, 2000, 2000, 1100, 1100], rows=[
        Row(role="header", cells=[Cell(text=""), Cell(text="2026"), Cell(text="2025"), Cell(text="AH (%)"), Cell(text="AV (%)")]),
        Row(role="body", cells=[Cell(text="a"), Cell(text="1"), Cell(text="2"), Cell(text="3"), Cell(text="4")])])
    el = render_table(t, PALETAS["azul"], width_twips=10200, kind="nota")
    legenda = xp(el, "./w:tr[1]/w:tc")
    assert len(legenda) == 2
    unidade_w = int(xp(legenda[1], "./w:tcPr/w:tcW/@w:w")[0])
    assert unidade_w >= 1600 and xp(legenda[1], "./w:tcPr/w:noWrap")
    span_titulo = int((xp(legenda[0], "./w:tcPr/w:gridSpan/@w:val") or ["1"])[0])
    span_unidade = int((xp(legenda[1], "./w:tcPr/w:gridSpan/@w:val") or ["1"])[0])
    assert span_titulo + span_unidade == 5


# ---------- estilo 1 (faixa institucional) nas tabelas das notas ----------

def test_titulo_da_tabela_em_etiqueta_escura(tab_nota):
    el = render_table(tab_nota, PALETAS["azul"], width_twips=10486, kind="nota")
    legenda = xp(el, "./w:tr[1]/w:tc[1]//w:p")[0]
    etiquetadas = [r for r in xp(legenda, "./w:r") if xp(r, "./w:rPr/w:shd/@w:fill") == [PALETAS["azul"].escuro]]
    assert "".join(txt(r) for r in etiquetadas).replace("\u00a0", " ").strip() == "Tabela 1"
    assert all(xp(r, "./w:rPr/w:color/@w:val") == ["FFFFFF"] and xp(r, "./w:rPr/w:b") for r in etiquetadas)
    resto = "".join(txt(r) for r in xp(legenda, "./w:r") if r not in etiquetadas)
    assert resto.startswith(" — Caixa e Equivalentes de Caixa")


def test_colunas_ah_e_av_com_tinta_e_linhas_com_fio_fino(tab_nota):
    el = render_table(tab_nota, PALETAS["verde"], width_twips=10486, kind="nota")
    linhas = xp(el, "./w:tr")
    cab = [txt(c) for c in xp(linhas[1], "./w:tc")]
    ah, av = cab.index("AH (%)"), cab.index("AV (%)")
    for tr in linhas[2:-1]:
        tcs = xp(tr, "./w:tc")
        for i, tc in enumerate(tcs):
            fill = xp(tc, "./w:tcPr/w:shd/@w:fill")
            assert fill == ([PALETAS["verde"].tinta] if i in (ah, av) else []), (i, fill)
            assert xp(tc, "./w:tcPr/w:tcBorders/w:bottom/@w:val") == ["single"]
    for tc in xp(linhas[-1], "./w:tc"):  # o total fica sem tinta
        assert not xp(tc, "./w:tcPr/w:shd")


def test_titulo_da_tabela_alinhado_a_esquerda_para_nao_esticar_a_justificacao(tab_nota):
    el = render_table(tab_nota, PALETAS["azul"], width_twips=10486, kind="nota")
    assert xp(el, "./w:tr[1]/w:tc[1]//w:p/w:pPr/w:jc/@w:val") == ["left"]
