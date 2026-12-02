from app.ingest.periodo import detect_periodo, rotulo
from app.model import Periodo


def test_maioria_e_aviso_dfc(fontes_parsed):
    p, av = detect_periodo(fontes_parsed)
    assert p == Periodo(trimestre=3, ano=2026)
    assert len(av) == 1 and "DFC" in av[0].mensagem and "31/10/2026" in av[0].mensagem


def test_apenas_bp(fontes_parsed):
    p, av = detect_periodo({"BP": fontes_parsed["BP"]})
    assert p == Periodo(trimestre=3, ano=2026) and av == []


def test_sem_fontes():
    assert detect_periodo({}) == (None, [])


def test_rotulo():
    assert rotulo(Periodo(trimestre=4, ano=2026)) == "4º Trimestre de 2026"


def test_ano_fora_do_intervalo_nao_quebra(fontes_parsed):
    from app.model import ParagraphBlock, Run
    dvp = fontes_parsed["DVP"].model_copy(deep=True)
    dvp.notas.append(ParagraphBlock(id="x", runs=[Run(text="Lei nº 4.320, de 17/03/1964 e 30/09/2206")]))
    p, av = detect_periodo({"DVP": dvp, "BP": fontes_parsed["BP"]})
    assert p == Periodo(trimestre=3, ano=2026) and av == []
