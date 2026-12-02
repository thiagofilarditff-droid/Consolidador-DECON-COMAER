import pytest

from app.ingest.builder import apply_source, ingest_source, new_project
from app.ingest.split import IngestError
from app.ingest.template_static import static_preview_blocks
from app.model import Project


def _h1(p):
    from app.model import ORDEM_FONTES
    out = []
    for tipo in ORDEM_FONTES:
        if tipo in p.fontes:
            out += [b for b in p.fontes[tipo].notas if b.kind == "heading" and b.level == 1]
    out += [b for b in p.dmpl_notas if b.kind == "heading" and b.level == 1]
    return out


def _tables(p):
    from app.model import ORDEM_FONTES
    out = []
    for tipo in ORDEM_FONTES:
        out += [b for b in p.fontes[tipo].notas if b.kind == "table"]
    return out


def test_21_notas_e_titulos(project_completo):
    h = _h1(project_completo)
    assert len(h) == 21
    assert [h[i].text for i in (15, 16, 18, 19, 20)] == [
        "Resultado Patrimonial do Exercício", "Execução Orçamentária da Receita",
        "Resultado Financeiro do Exercício", "Geração Líquida de Caixa e Equivalente de Caixa",
        "Demonstração das Mutações do Patrimônio Líquido"]
    assert [x.numero for x in h] == [str(i) for i in range(1, 22)]


def test_34_tabelas_numeradas(project_completo):
    t = _tables(project_completo)
    assert [x.numero for x in t] == list(range(1, 35))
    dvp_tabelas = [b for b in project_completo.fontes["DVP"].notas if b.kind == "table"]
    assert dvp_tabelas[0].numero == 23


def test_subnota_numero(project_completo):
    rc = next(b for b in project_completo.fontes["BO"].notas if b.kind == "heading" and b.text == "Receitas Correntes")
    assert rc.numero == "17.1"


def test_dmpl_em_branco(project_completo):
    t = project_completo.dmpl_tabela
    assert t.rows[0].cells[0].text == "Especificação"
    for r in t.rows:
        if r.role in ("body", "total"):
            assert all(c.text == "" for c in r.cells[2:]), [c.text for c in r.cells]
    assert any(r.role in ("body", "total") for r in t.rows)


def test_reaplicar_nao_duplica(fontes, project_completo):
    p = project_completo
    path = fontes["BP"]
    fonte, av = ingest_source(path.name, path.read_bytes())
    p2 = apply_source(p, fonte, av)
    assert len(p2.avisos) == len(p.avisos)
    assert len(_h1(p2)) == 21


def test_roundtrip_json(project_completo):
    assert Project.model_validate_json(project_completo.model_dump_json()) == project_completo


def test_static_apresentacao():
    blocos = static_preview_blocks()
    assert set(blocos) == {"capa", "siglas", "apresentacao", "base_preparacao"}
    primeiro = blocos["apresentacao"][0]
    assert primeiro.kind == "paragraph"
    assert "".join(r.text for r in primeiro.runs).startswith("A Diretoria de Economia e Finanças da Aeronáutica")
    assert any(b.kind == "table" for b in blocos["siglas"])


def test_periodo_adotado(project_completo):
    assert project_completo.periodo.trimestre == 3 and project_completo.periodo.ano == 2026
    assert sum("DFC" in a.mensagem for a in project_completo.avisos if a.origem == "Período") == 1


def test_nome_desconhecido():
    with pytest.raises(IngestError, match="não reconhecido"):
        ingest_source("Relatorio.docx", b"x")


def test_docx_invalido():
    with pytest.raises(IngestError, match="não é um documento Word válido"):
        ingest_source("BP_x.docx", b"isto nao e um docx")


def test_dmpl_cabecalho_com_mescla_vertical(project_completo):
    t = project_completo.dmpl_tabela
    assert [r.role for r in t.rows[:3]] == ["header", "header", "header"]


def test_ids_de_blocos_sao_unicos(project_completo):
    p = project_completo
    ids = [p.dmpl_tabela.id] + [b.id for b in p.dmpl_notas]
    for f in p.fontes.values():
        ids += [t.id for t in f.demo_tables] + [b.id for b in f.notas]
    assert len(ids) == len(set(ids))


def test_periodo_segue_o_detectado_ate_ser_escolhido(fontes):
    p = new_project()
    for t in ("DFC", "BP", "DVP", "BO", "BF"):          # DFC (4º tri) primeiro
        path = fontes[t]
        fonte, av = ingest_source(path.name, path.read_bytes())
        p = apply_source(p, fonte, av)
    assert p.periodo.trimestre == 3 and p.periodo_manual is False
    p2 = p.model_copy(update={"periodo": p.periodo.model_copy(update={"trimestre": 2}), "periodo_manual": True})
    path = fontes["BF"]
    fonte, av = ingest_source(path.name, path.read_bytes())
    assert apply_source(p2, fonte, av).periodo.trimestre == 2
