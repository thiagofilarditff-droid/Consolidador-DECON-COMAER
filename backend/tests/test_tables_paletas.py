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
    assert texto(rows[0]) .startswith("Tabela 1 — Caixa e Equivalentes de Caixa – Composição")
    assert "SEQ Tabela" in "".join(xp(rows[0], ".//w:instrText/text()"))
    assert xp(rows[0], ".//w:bookmarkStart/@w:name") == ["_TocTab001"]
    assert texto(rows[0]).endswith("R$ milhares")
    assert set(xp(rows[1], ".//w:shd/@w:fill")) == {"DEEAF6"}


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


def test_demonstracoes_usam_10pt_para_os_numeros_nao_quebrarem(tab_demo, tab_nota):
    demo = render_table(tab_demo, PALETAS["azul"], width_twips=10488, kind="demo")
    assert set(xp(demo, ".//w:r/w:rPr/w:sz/@w:val")) == {"20"}
    assert set(xp(demo, ".//w:r/w:rPr/w:szCs/@w:val")) == {"20"}
    nota = render_table(tab_nota, PALETAS["azul"], width_twips=10486, kind="nota")
    assert "20" not in xp(nota, ".//w:rPr/w:sz/@w:val")  # tabelas das notas mantêm o tamanho do texto


def test_ultima_linha_da_demonstracao_fica_junto_da_fonte(tab_demo):
    demo = render_table(tab_demo, PALETAS["azul"], width_twips=10488, kind="demo")
    linhas = xp(demo, "./w:tr")
    assert all(xp(p, "./w:pPr/w:keepNext") for p in xp(linhas[-1], ".//w:p"))
    assert not xp(linhas[0], ".//w:p/w:pPr/w:keepNext")
    assert set(xp(demo, ".//w:tcMar/w:top/@w:w")) == {"20"}
