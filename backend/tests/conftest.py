from pathlib import Path
import pytest

FIX = Path(__file__).parent / "fixtures"
NOMES = {
    "BP": "BP_e_Notas_Explicativas_2026.docx",
    "DVP": "DVP_COMAER_2026_4.docx",
    "BO": "BO_SUCONT_2_2026_com_tabelas.docx",
    "BF": "BF_e_Nota_2026_09.docx",
    "DFC": "DFC_e_Nota_2026_10.docx",
}


@pytest.fixture(scope="session")
def fontes():
    return {k: FIX / "fontes" / v for k, v in NOMES.items()}


@pytest.fixture(scope="session")
def modelo():
    return FIX / "modelo.docx"


def carregar_fonte(tipo, path):
    """Monta uma Fonte a partir de um arquivo de amostra (ajuda dos testes)."""
    from app.ingest.notes_parser import parse_notes
    from app.ingest.reader import read_docx
    from app.ingest.split import split_source
    from app.model import Fonte

    demo, rest = split_source(tipo, read_docx(path))
    notas, _ = parse_notes(tipo, rest)
    return Fonte(tipo=tipo, arquivo=Path(path).name, demo_tables=demo, notas=notas)


@pytest.fixture(scope="session")
def fontes_parsed(fontes):
    return {k: carregar_fonte(k, v) for k, v in fontes.items()}


@pytest.fixture(scope="session")
def project_completo(fontes):
    from app.ingest.builder import apply_source, ingest_source, new_project

    p = new_project()
    for path in fontes.values():
        fonte, av = ingest_source(path.name, path.read_bytes())
        p = apply_source(p, fonte, av)
    return p
