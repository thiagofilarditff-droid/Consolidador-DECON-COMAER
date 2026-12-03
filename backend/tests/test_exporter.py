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
    return "\n".join(t for k in kids[a:b] if k.tag.endswith("}p") and (t := paragraph_text(k)).strip())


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


# ---------- ajustes pedidos após o 1º teste no Word ----------

def zona_demonstracoes(doc):
    kids = body_children(doc)
    i0 = heading_index(doc, "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS")
    i1 = heading_index(doc, "Base de Preparação")
    return kids[i0 + 1:i1]


def e_quebra_de_pagina(e):
    return e.tag.endswith("}p") and any(b.get(f"{{{W}}}type") == "page" for b in e.iter(f"{{{W}}}br"))


def e_paragrafo_vazio_simples(e):
    return (e.tag.endswith("}p") and not txt(e).strip() and not xp(e, ".//w:sectPr")
            and not e_quebra_de_pagina(e) and not xp(e, ".//w:drawing"))


def test_sem_paragrafos_vazios_antes_de_quebra_de_pagina_ou_de_secao(saida):
    zona = zona_demonstracoes(saida[1])
    for i, e in enumerate(zona[1:], 1):
        if xp(e, "./w:pPr/w:sectPr") or e_quebra_de_pagina(e):
            assert not e_paragrafo_vazio_simples(zona[i - 1]), f"vazio antes da quebra no índice {i}"


def test_quebras_viram_pagebreakbefore_no_paragrafo_seguinte(saida):
    doc = saida[1]
    zona = zona_demonstracoes(doc)
    assert not [e for e in zona if e_quebra_de_pagina(e)]
    for titulo in ("Demonstração das Variações Patrimoniais", "Balanço Orçamentário",
                   "Execução dos Restos a Pagar não Processados", "Demonstração dos Fluxos de Caixa",
                   "Quadro de Compensações"):
        alvo = next(e for e in zona if e.tag.endswith("}p") and paragraph_text(e).strip().startswith(titulo))
        assert xp(alvo, "./w:pPr/w:pageBreakBefore"), titulo


def test_fonte_segoe_ui_em_todo_o_documento(saida):
    doc = saida[1]
    partes = [doc.element, doc.styles.element] + [
        p.element for p in doc.part.package.iter_parts() if re.search(r"/word/(header|footer)\d+\.xml$", str(p.partname))]
    for raiz in partes:
        for rf in xp(raiz, "//w:rFonts"):
            if rf.get(f"{{{W}}}ascii") == "Cambria Math":
                continue
            assert rf.get(f"{{{W}}}asciiTheme") is None and rf.get(f"{{{W}}}hAnsiTheme") is None
            for attr in ("ascii", "hAnsi"):
                v = rf.get(f"{{{W}}}{attr}")
                assert v in (None, "Segoe UI"), v
    padrao = xp(doc.styles.element, "//w:docDefaults//w:rFonts")[0]
    assert padrao.get(f"{{{W}}}ascii") == "Segoe UI" and padrao.get(f"{{{W}}}hAnsi") == "Segoe UI"


def test_fonte_siafi_com_9pt(saida):
    doc = saida[1]
    alvo = [p for p in xp(doc.element, "//w:p") if txt(p).strip().startswith("Fonte: SIAFI")]
    assert len(alvo) >= 30
    for p in alvo:
        runs = [r for r in xp(p, "./w:r") if txt(r)]
        assert runs
        for r in runs:
            assert xp(r, "./w:rPr/w:sz/@w:val") == ["18"] and xp(r, "./w:rPr/w:szCs/@w:val") == ["18"], txt(p)


def test_espaco_de_12pt_antes_do_titulo_das_tabelas(saida):
    doc = saida[1]
    i = heading_index(doc, "NOTAS EXPLICATIVAS")
    tabelas = [k for k in body_children(doc)[i + 1:] if k.tag.endswith("}tbl")]
    assert len(tabelas) == 34
    for t in tabelas:
        assert xp(t, "./w:tr[1]//w:p[1]/w:pPr/w:spacing/@w:before")[0] == "240"


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("soffice") is None or shutil.which("pdftotext") is None, reason="LibreOffice/poppler ausentes")
def test_nenhuma_pagina_em_branco(saida, tmp_path):
    f = tmp_path / "s.docx"
    f.write_bytes(saida[0])
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp_path), str(f)],
                   capture_output=True, timeout=240, check=True)
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(tmp_path / "s.pdf")], capture_output=True, text=True).stdout).group(1))
    vazias = []
    for p in range(1, n + 1):
        t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), str(tmp_path / "s.pdf"), "-"], capture_output=True, text=True).stdout
        corpo = [l for l in t.splitlines() if l.strip() and not l.startswith(("Notas Explicativas às", "Subdiretoria de Contabilidade", "Página "))]
        if not corpo:
            vazias.append(p)
    assert vazias == []


def test_enchimento_da_capa_tem_altura_independente_da_fonte(saida):
    doc = saida[1]
    kids = body_children(doc)
    capa = []
    for e in kids:
        capa.append(e)
        if xp(e, "./w:pPr/w:sectPr"):
            break
    vazios = [e for e in capa if e_paragrafo_vazio_simples(e)]
    assert len(vazios) > 10
    for e in vazios:
        assert xp(e, "./w:pPr/w:spacing/@w:lineRule") == ["exact"], "enchimento da capa deve ter linha fixa"


def test_12pt_antes_do_titulo_de_cada_nota(saida):
    doc = saida[1]
    i = heading_index(doc, "NOTAS EXPLICATIVAS")
    titulos = [k for k in body_children(doc)[i + 1:]
               if k.tag.endswith("}p") and style_name(k, doc) in ("Heading 1", "Heading 2")]
    assert len(titulos) >= 21
    for t in titulos:
        assert xp(t, "./w:pPr/w:spacing/@w:before") == ["240"]


def test_fonte_siafi_com_a_palavra_fonte_em_negrito(saida):
    doc = saida[1]
    alvo = [p for p in xp(doc.element, "//w:p") if txt(p).strip().startswith("Fonte: SIAFI")]
    assert len(alvo) >= 30
    for p in alvo:
        runs = [r for r in xp(p, "./w:r") if txt(r).strip()]
        assert txt(runs[0]) == "Fonte" and xp(runs[0], "./w:rPr/w:b"), txt(p)
        assert all(not xp(r, "./w:rPr/w:b") for r in runs[1:]), txt(p)


def test_r_milhares_dos_quadros_em_11pt(saida):
    doc = saida[1]
    zona = zona_demonstracoes(doc)
    alvo = [p for p in zona if p.tag.endswith("}p") and txt(p).strip() == "R$ milhares"]
    assert len(alvo) >= 10
    for p in alvo:
        assert all(xp(r, "./w:rPr/w:sz/@w:val") == ["22"] for r in xp(p, "./w:r") if txt(r))


def test_campos_do_word_balanceados_e_sumario_terminado(saida):
    """Regressão: o fim do campo do Sumário (parágrafo 'vazio' com fldChar end) tinha sido removido."""
    x = etree.tostring(saida[1].element, encoding="unicode")
    b, s, e = (len(re.findall(f'fldCharType="{t}"', x)) for t in ("begin", "separate", "end"))
    assert b == s == e and b > 100
    toc = next(p for p in xp(saida[1].element, "//w:p") if "TOC \\o" in "".join(xp(p, ".//w:instrText/text()")))
    # o campo aberto neste parágrafo precisa fechar depois do último item do sumário
    depois = toc.getnext()
    fechou = False
    while depois is not None:
        if xp(depois, ".//w:fldChar[@w:fldCharType='end']") and not xp(depois, ".//w:hyperlink"):
            fechou = True
            break
        depois = depois.getnext()
    assert fechou


def test_numeros_da_coluna_ne_viram_hyperlink_para_a_nota(saida):
    doc = saida[1]
    zona = zona_demonstracoes(doc)
    tabelas = [e for e in zona if e.tag.endswith("}tbl")]
    links = [h for t in tabelas for h in xp(t, ".//w:hyperlink")]
    assert len(links) >= 25
    marcadores = set(xp(doc.element, "//w:bookmarkStart/@w:name"))
    assert all(h.get(f"{{{W}}}anchor") in marcadores for h in links)
    # BP, Ativo: "Caixa e Equivalentes de Caixa" -> nota 1 (1º título das notas)
    linha = next(r for r in xp(tabelas[0], "./w:tr") if txt(r).startswith("Caixa e Equivalentes de Caixa"))
    h = xp(linha, ".//w:hyperlink")[0]
    assert txt(h) == "1" and h.get(f"{{{W}}}anchor") == "_RefNota001"
    assert xp(h, ".//w:rStyle/@w:val") == ["Hyperlink"]
    # "Demais Créditos…" também aponta para a nota de Créditos a Curto Prazo (2)
    linha = next(r for r in xp(tabelas[0], "./w:tr") if txt(r).startswith("Demais Créditos e Valores a Curto Prazo"))
    assert txt(xp(linha, ".//w:hyperlink")[0]) == "2"


def test_numeros_de_pagina_em_cache_nao_ficam_defasados(saida):
    """Os números de página do modelo são de outro documento: o cache sai vazio e o Word preenche ao abrir."""
    doc = saida[1]
    for h in xp(doc.element, "//w:hyperlink[.//w:instrText[contains(., 'PAGEREF')]]"):
        runs = xp(h, "./w:r")
        sep = next(i for i, r in enumerate(runs) if xp(r, "./w:fldChar[@w:fldCharType='separate']"))
        assert "".join(txt(r) for r in runs[sep + 1:]) == "", txt(h)


def test_quebras_de_linha_do_texto_viram_paragrafos_para_nao_esticar_a_justificacao(project_completo):
    p = project_completo.model_copy(deep=True)
    alvo = next(b for b in p.fontes["BP"].notas if b.kind == "paragraph" and any("\n" in r.text for r in b.runs))
    original = "".join(r.text for r in alvo.runs)
    doc = docx.Document(io.BytesIO(export_docx(p)))
    kids = body_children(doc)
    i = heading_index(doc, "NOTAS EXPLICATIVAS")
    zona = kids[i + 1:]
    assert not [b for e in zona for b in xp(e, ".//w:br") if b.get(f"{{{W}}}type") in (None, "textWrapping")]
    textos = [paragraph_text(e) for e in zona if e.tag.endswith("}p")]
    trechos = original.split("\n")
    assert any(textos[k:k + len(trechos)] == trechos for k in range(len(textos)))


def test_campos_do_sumario_e_da_lista_marcados_para_atualizar_ao_abrir(saida):
    campos = [p for p in xp(saida[1].element, "//w:p")
              if any(s in "".join(xp(p, ".//w:instrText/text()")) for s in ("TOC \\o", "TOC \\h \\z \\c"))]
    assert len(campos) == 2
    for p in campos:
        assert xp(p, ".//w:fldChar[@w:fldCharType='begin']/@w:dirty")[0] == "true"


def test_projeto_antigo_salvo_no_navegador_tambem_exporta_com_links(project_completo):
    antigo = project_completo.model_copy(deep=True)
    antigo.versao = 1
    for t in [t for f in antigo.fontes.values() for t in f.demo_tables] + [antigo.dmpl_tabela]:
        for r in t.rows:
            for c in r.cells:
                c.ne_ref = c.link = None
    for blocos in [f.notas for f in antigo.fontes.values()] + [antigo.dmpl_notas]:
        for b in blocos:
            if b.kind == "heading":
                b.origem_numero = None
    doc = docx.Document(io.BytesIO(export_docx(antigo)))
    tabelas = [e for e in zona_demonstracoes(doc) if e.tag.endswith("}tbl")]
    assert len([h for t in tabelas for h in xp(t, ".//w:hyperlink")]) >= 25


def test_links_da_coluna_ne_nao_usam_marcadores_que_o_word_apaga(saida):
    """O Word remove os marcadores '_Toc…' ao atualizar o Sumário; os links da coluna NE usam '_RefNota…'."""
    doc = saida[1]
    tabelas = [e for e in zona_demonstracoes(doc) if e.tag.endswith("}tbl")]
    ancoras = {h.get(f"{{{W}}}anchor") for t in tabelas for h in xp(t, ".//w:hyperlink")}
    assert len(ancoras) >= 15
    assert not [a for a in ancoras if a.startswith("_Toc")]
    marcadores = set(xp(doc.element, "//w:bookmarkStart/@w:name"))
    assert ancoras <= marcadores
    # cada título de nota tem o marcador do Sumário e o do link (mesmo parágrafo)
    titulo = next(p for p in xp(doc.element, "//w:p") if xp(p, "./w:bookmarkStart[@w:name='_RefNota001']"))
    assert xp(titulo, "./w:bookmarkStart[@w:name='_TocNota001']")


def test_titulos_das_notas_com_barra_lateral_na_cor_da_paleta(project_completo):
    for pid, nivel_sz in (("azul", "36"), ("verde", "36")):
        p = project_completo.model_copy(update={"paleta": pid})
        doc = docx.Document(io.BytesIO(export_docx(p)))
        i = heading_index(doc, "NOTAS EXPLICATIVAS")
        h1 = [k for k in body_children(doc)[i + 1:] if k.tag.endswith("}p") and style_name(k, doc) == "Heading 1"]
        h2 = [k for k in body_children(doc)[i + 1:] if k.tag.endswith("}p") and style_name(k, doc) == "Heading 2"]
        from app.export.paletas import PALETAS
        for t in h1:
            assert xp(t, "./w:pPr/w:pBdr/w:left/@w:color") == [PALETAS[pid].escuro]
            assert xp(t, "./w:pPr/w:pBdr/w:left/@w:sz") == [nivel_sz]
            assert all(xp(r, "./w:rPr/w:color/@w:val") == [PALETAS[pid].escuro] for r in xp(t, "./w:r") if txt(r))
        for t in h2:
            assert xp(t, "./w:pPr/w:pBdr/w:left/@w:sz") == ["18"]  # barra mais fina nas subnotas


def test_sem_borda_de_pagina(saida):
    raiz = saida[1].element
    assert xp(raiz, "//w:pgBorders") == []
    assert len(xp(raiz, "//w:sectPr")) >= 9  # as seções (e a orientação das páginas) continuam
