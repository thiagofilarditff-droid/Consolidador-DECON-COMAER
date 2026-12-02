import io
import re
import shutil
import subprocess

import docx
import pytest
from lxml import etree

from app.export.exporter import export_docx
from app.model import Periodo
from app.modelo import MODELO_PATH, body_children, paragraph_text, style_name

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}


def xp(el, path):
    return etree.XPath(path, namespaces=NS)(el)


def txt(el):
    return "".join(xp(el, ".//w:t/text()"))


@pytest.fixture(scope="module")
def saida(project_completo):
    data = export_docx(project_completo)
    return data, docx.Document(io.BytesIO(data))


def heading_index(doc, texto, nivel="Heading 1", start=0):
    kids = body_children(doc)
    for i in range(start, len(kids)):
        el = kids[i]
        if el.tag.endswith("}p") and style_name(el, doc) == nivel and paragraph_text(el).strip().startswith(texto):
            return i
    raise AssertionError(texto)


def cabecalhos_e_capa(doc):
    textos = []
    kids = body_children(doc)
    for el in kids:
        textos.append(txt(el))
        if xp(el, "./w:pPr/w:sectPr"):
            break
    for part in doc.part.package.iter_parts():
        if re.search(r"/word/(header|footer)\d+\.xml$", str(part.partname)):
            textos.append(txt(part.element))
    return " ".join(textos)


def test_trimestre_na_capa_e_cabecalhos(project_completo, saida):
    assert "3º Trimestre de 2026" in cabecalhos_e_capa(saida[1])
    p4 = project_completo.model_copy(update={"periodo": Periodo(trimestre=4, ano=2026)})
    d4 = docx.Document(io.BytesIO(export_docx(p4)))
    t = cabecalhos_e_capa(d4)
    assert "4º Trimestre de 2026" in t and "3º Trimestre" not in t


def test_zona_das_demonstracoes(saida):
    doc = saida[1]
    kids = body_children(doc)
    i0 = heading_index(doc, "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS")
    i1 = heading_index(doc, "Base de Preparação")
    tabs = [k for k in kids[i0:i1] if k.tag.endswith("}tbl")]
    assert len(tabs) == 13
    assert txt(xp(tabs[0], ".//w:tc")[0]) == "ATIVO"
    dmpl = tabs[-1]
    linhas = xp(dmpl, "./w:tr")
    assert txt(linhas[0]).startswith("Especificação")
    assert all(txt(c) == "" for c in xp(linhas[4], "./w:tc")[2:])


def test_notas_21_titulos_34_tabelas(saida):
    doc = saida[1]
    kids = body_children(doc)
    i = heading_index(doc, "NOTAS EXPLICATIVAS")
    zona = kids[i + 1:]
    h1 = [k for k in zona if k.tag.endswith("}p") and style_name(k, doc) == "Heading 1"]
    tabs = [k for k in zona if k.tag.endswith("}tbl")]
    assert len(h1) == 21 and len(tabs) == 34
    assert paragraph_text(h1[-1]) == "Demonstração das Mutações do Patrimônio Líquido"
    assert "Geração Líquida de Caixa e Equivalentes de Caixa – Composição por Atividade" in txt(xp(tabs[-1], "./w:tr")[0])


def test_hyperlinks_sem_ancora_orfa(saida):
    root = saida[1].element
    ancoras = set(xp(root, "//w:hyperlink/@w:anchor"))
    marcadores = set(xp(root, "//w:bookmarkStart/@w:name"))
    assert ancoras and not (ancoras - marcadores)


def test_sumario_e_lista_de_tabelas(saida):
    doc = saida[1]
    toc = [p for p in doc.element.body.iterchildren() if p.tag.endswith("}p") and style_name(p, doc) in ("toc 1", "toc 2")]
    notas = [p for p in toc if re.match(r"^\d+(\.\d+)*\.\t", paragraph_text(p))]
    assert len([p for p in notas if style_name(p, doc) == "toc 1"]) == 21
    assert any(paragraph_text(p).startswith("17.1.\tReceitas Correntes") for p in notas)
    lot = [p for p in doc.element.body.iterchildren() if p.tag.endswith("}p") and style_name(p, doc) == "table of figures"]
    assert len(lot) == 34
    assert paragraph_text(lot[0]).startswith("Tabela 1 — Caixa e Equivalentes de Caixa")


def trecho(doc, de, ate):
    kids = body_children(doc)
    a = heading_index(doc, de)
    b = heading_index(doc, ate, start=a + 1)
    return "\n".join(paragraph_text(k) for k in kids[a:b] if k.tag.endswith("}p"))


def test_partes_fixas_inalteradas(saida):
    modelo = docx.Document(str(MODELO_PATH))
    for de, ate in (("APRESENTAÇÃO", "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS"),
                    ("Base de Preparação", "NOTAS EXPLICATIVAS")):
        assert trecho(saida[1], de, ate) == trecho(modelo, de, ate)


def test_updatefields_e_tamanho(saida, project_completo):
    data, doc = saida
    assert xp(doc.settings.element, "//w:updateFields")
    assert len(data) < 4_000_000
    assert len(project_completo.model_dump_json().encode()) < 4_000_000


def test_paleta_verde_sem_cores_de_outras(project_completo):
    p = project_completo.model_copy(update={"paleta": "verde"})
    doc = docx.Document(io.BytesIO(export_docx(p)))
    kids = body_children(doc)
    i0 = heading_index(doc, "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS")
    i1 = heading_index(doc, "Base de Preparação")
    i2 = heading_index(doc, "NOTAS EXPLICATIVAS")
    tabs = [k for k in kids[i0:i1] + kids[i2:] if k.tag.endswith("}tbl")]
    xml = "".join(etree.tostring(t, encoding="unicode") for t in tabs)
    for cor in ("285F98", "305496", "DEEAF6"):
        assert cor not in xml
    assert "1E6B52" in xml


def test_texto_editado_com_caracteres_especiais(project_completo):
    p = project_completo.model_deep_copy() if hasattr(project_completo, "model_deep_copy") else project_completo.model_copy(deep=True)
    alvo = next(b for b in p.fontes["BF"].notas if b.kind == "paragraph")
    alvo.runs = [type(alvo.runs[0])(text='Texto editado & <teste> "q"\nsegunda linha')]
    doc = docx.Document(io.BytesIO(export_docx(p)))
    corpo = etree.tostring(doc.element, encoding="unicode")
    assert "Texto editado &amp; &lt;teste&gt;" in corpo and "segunda linha" in corpo


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice ausente")
def test_converte_para_pdf(saida, tmp_path):
    f = tmp_path / "saida.docx"
    f.write_bytes(saida[0])
    r = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp_path), str(f)],
                       capture_output=True, timeout=240)
    assert r.returncode == 0 and (tmp_path / "saida.pdf").exists()


def test_caracteres_de_controle_nao_derrubam_a_exportacao(project_completo):
    p = project_completo.model_copy(deep=True)
    sujo = "a\u000bb\u0000c￾d"
    par = next(b for b in p.fontes["BF"].notas if b.kind == "paragraph")
    par.runs[0].text = sujo
    cab = next(b for b in p.fontes["BF"].notas if b.kind == "heading")
    cab.text = sujo
    tab = next(b for b in p.fontes["BF"].notas if b.kind == "table")
    tab.caption = sujo
    tab.rows[1].cells[0].text = sujo
    doc = docx.Document(io.BytesIO(export_docx(p)))
    corpo = etree.tostring(doc.element, encoding="unicode")
    assert "abcd" not in corpo and "a" in corpo and "\u0000" not in corpo
