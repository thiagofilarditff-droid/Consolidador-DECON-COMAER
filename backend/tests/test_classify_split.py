import pytest

from app.ingest.classify import classify_filename
from app.ingest.reader import RawTable, read_docx
from app.ingest.split import IngestError, split_source
from app.model import TABELAS_DEMO


@pytest.mark.parametrize("name,tipo", [
    ("BP_e_Notas_Explicativas_2026.docx", "BP"), ("a6c46f53-BP_e_Notas_Explicativas_2026.docx", "BP"),
    ("DVP_COMAER_2026_4.docx", "DVP"), ("BO_SUCONT_2_2026_com_tabelas.docx", "BO"),
    ("bf_e_nota_2026_09.docx", "BF"), ("DFC_e_Nota_2026_10.docx", "DFC"),
    ("Relatorio.docx", None), ("BP_e_Notas.pdf", None)])
def test_classify(name, tipo):
    assert classify_filename(name) == tipo


@pytest.mark.parametrize("tipo,first_note", [
    ("BP", "Nota Explicativa 1: Caixa e Equivalente de Caixa"),
    ("DVP", "16 — Nota explicativa da DVP"),
    ("BO", "17. Execução Orçamentária da Receita"),
    ("BF", "19. Resultado Financeiro do Exercício"),
    ("DFC", "Notas Explicativas às Demonstrações Contábeis – COMAER – Outubro de 2026 / Subcontabilidade – DIREF / SEFA")])
def test_split(fontes, tipo, first_note):
    demo, rest = split_source(tipo, read_docx(fontes[tipo]))
    assert len(demo) == TABELAS_DEMO[tipo]
    assert rest[0].text.startswith(first_note[:40])


def test_split_too_few_tables(fontes):
    items = [i for i in read_docx(fontes["BP"]) if not isinstance(i, RawTable)]
    with pytest.raises(IngestError, match="esperado 5"):
        split_source("BP", items)


@pytest.mark.parametrize("tipo,remover", [("BP", 4), ("BO", 3), ("DFC", 1), ("DVP", 1)])
def test_final_quadro_faltando_com_notas_tem_tabelas(fontes, tipo, remover):
    """Revisão final: sem um quadro de demonstração, a 1ª tabela das notas não pode virar quadro."""
    n = TABELAS_DEMO[tipo]
    items, vistas = [], 0
    for it in read_docx(fontes[tipo]):
        if isinstance(it, RawTable):
            vistas += 1
            if vistas == remover and n > 1 or (n == 1 and vistas == 1):
                continue
        items.append(it)
    with pytest.raises(IngestError, match="esperado"):
        split_source(tipo, items)


def test_modelo_enviado_como_bp_e_rejeitado(modelo):
    with pytest.raises(IngestError, match="esperado"):
        split_source("BP", read_docx(modelo))
