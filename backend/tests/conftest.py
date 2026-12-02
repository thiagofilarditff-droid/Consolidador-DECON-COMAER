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
