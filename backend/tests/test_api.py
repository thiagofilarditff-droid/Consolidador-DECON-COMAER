import importlib.util
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import FIX, NOMES

client = TestClient(app)
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def enviar(projeto: dict, nome: str, dados: bytes):
    return client.post("/api/fontes", files={"arquivo": (nome, dados, DOCX)},
                       data={"projeto": json.dumps(projeto)})


def projeto_com(tipos):
    proj = client.post("/api/projetos").json()
    for t in tipos:
        n = NOMES[t]
        r = enviar(proj, n, (FIX / "fontes" / n).read_bytes())
        assert r.status_code == 200, r.text
        proj = r.json()["projeto"]
    return proj


def test_criar_e_enviar_as_cinco_fontes():
    proj = projeto_com(["BP", "DVP", "BO", "BF", "DFC"])
    assert len(proj["fontes"]) == 5 and proj["periodo"] == {"trimestre": 3, "ano": 2026}


def test_nome_desconhecido_422_e_projeto_inalterado():
    proj = client.post("/api/projetos").json()
    r = enviar(proj, "Relatorio.docx", b"x")
    assert r.status_code == 422
    assert "não reconhecido" in r.json()["erro"] and r.json()["projeto"] == proj


def test_docx_invalido_422_nao_500():
    proj = client.post("/api/projetos").json()
    r = enviar(proj, "BP_x.docx", b"isto nao e um docx")
    assert r.status_code == 422 and "não é um documento Word válido" in r.json()["erro"]


def test_arquivo_grande_413():
    proj = client.post("/api/projetos").json()
    r = enviar(proj, "BP_x.docx", b"0" * 4_500_000)
    assert r.status_code == 413 and "4 MB" in r.json()["erro"]


def test_renumerar_devolve_projeto():
    proj = projeto_com(["BP"])
    r = client.post("/api/renumerar", json=proj)
    assert r.status_code == 200 and r.json()["id"] == proj["id"]


def test_exportar_sem_dfc_409():
    proj = projeto_com(["BP", "DVP", "BO", "BF"])
    r = client.post("/api/exportar", json=proj)
    assert r.status_code == 409 and "DFC" in r.json()["detail"]


def test_exportar_completo():
    proj = projeto_com(["BP", "DVP", "BO", "BF", "DFC"])
    r = client.post("/api/exportar", json=proj)
    assert r.status_code == 200 and r.content[:2] == b"PK"
    assert "Notas_Explicativas_COMAER_3T2026.docx" in r.headers["content-disposition"]
    assert len(r.content) < 4_500_000


def test_paletas_e_estatico():
    pal = client.get("/api/paletas").json()
    assert [p["id"] for p in pal] == ["azul", "verde", "grafite"]
    assert pal[0]["nome"].startswith("Azul e Branco")
    assert set(client.get("/api/estatico").json()) == {"capa", "siglas", "apresentacao", "base_preparacao"}


def test_entrada_da_vercel_expoe_app():
    raiz = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("vercel_index", raiz / "api" / "index.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert len(TestClient(mod.app).get("/api/paletas").json()) == 3
