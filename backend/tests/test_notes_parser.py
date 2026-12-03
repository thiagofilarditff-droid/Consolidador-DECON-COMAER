from app.ingest.notes_parser import parse_notes
from app.ingest.reader import RawParagraph, read_docx
from app.ingest.split import split_source
from app.model import Run


def notes_of(fontes, tipo):
    _, rest = split_source(tipo, read_docx(fontes[tipo]))
    return parse_notes(tipo, rest)


def heads(blocks, lvl):
    return [b.text for b in blocks if b.kind == "heading" and b.level == lvl]


def tables(blocks):
    return [b for b in blocks if b.kind == "table"]


def test_bp(fontes):
    b, av = notes_of(fontes, "BP")
    assert len(heads(b, 1)) == 15 and heads(b, 1)[0] == "Caixa e Equivalente de Caixa"
    assert "Bens Móveis" in heads(b, 2)
    assert "Obrigações Contratuais – Por Contratado" in heads(b, 2)
    assert len(tables(b)) == 22
    assert tables(b)[0].caption == "Caixa e Equivalentes de Caixa – Composição"
    assert tables(b)[0].fonte == "Fonte: SIAFI."
    assert any("XXXX" in p for x in b if x.kind == "paragraph" for p in x.pendencias)


def test_dvp(fontes):
    b, av = notes_of(fontes, "DVP")
    assert heads(b, 1) == ["Resultado Patrimonial do Exercício"]
    assert len(tables(b)) == 2 and tables(b)[0].caption.startswith("Variações Patrimoniais Aumentativas")
    assert not any(x.kind == "paragraph" and "unidade do arquivo" in "".join(r.text for r in x.runs) for x in b)
    paras = [x for x in b if x.kind == "paragraph"]
    assert any(p.runs and "".join(r.text for r in p.runs).startswith("1. Desvalorização") for p in paras)
    assert any(x.pendencias for x in paras)


def test_bo(fontes):
    b, _ = notes_of(fontes, "BO")
    assert heads(b, 1) == ["Execução Orçamentária da Receita", "Execução Orçamentária da Despesa"]
    assert heads(b, 2) == ["Receitas Correntes", "Receitas de Capital", "Despesas Correntes", "Despesas de Capital"]
    assert len(tables(b)) == 8 and tables(b)[0].caption == "Receitas Realizadas – Composição"


def test_bf_dfc(fontes):
    bf, _ = notes_of(fontes, "BF")
    dfc, _ = notes_of(fontes, "DFC")
    assert heads(bf, 1) == ["Resultado Financeiro do Exercício"] and len(tables(bf)) == 1
    assert heads(dfc, 1) == ["Geração Líquida de Caixa e Equivalente de Caixa"]
    assert len(heads(dfc, 2)) == 4 and len(tables(dfc)) == 1
    assert not any(x.kind == "paragraph" and "Outubro de 2026 /" in x.runs[0].text for x in dfc)


def test_cross_reference_warning():
    t = "X. Conforme Nota n° 8 e Tabela 22."
    items = [RawParagraph(text=t, runs=[Run(text=t)])]
    _, av = parse_notes("BO", items)
    assert sum("Referência a número" in a.mensagem for a in av) == 2


def test_numero_de_origem_dos_titulos(fontes):
    bp, _ = notes_of(fontes, "BP")
    h1 = [b for b in bp if b.kind == "heading" and b.level == 1]
    assert [h.origem_numero for h in h1] == [str(i) for i in range(1, 16)]
    bo, _ = notes_of(fontes, "BO")
    assert [b.origem_numero for b in bo if b.kind == "heading"] == ["17", "17.1", "17.2", "18", "18.1", "18.2"]
    dvp, _ = notes_of(fontes, "DVP")
    assert [b.origem_numero for b in dvp if b.kind == "heading"] == ["16"]
