"""Novo projeto, ingestão de uma fonte e aplicação ao projeto."""
from __future__ import annotations

import re
import unicodedata
import uuid
from datetime import datetime, timezone

from app.ingest.classify import classify_filename
from app.ingest.notes_parser import parse_notes
from app.ingest.periodo import detect_periodo
from app.ingest.reader import read_docx, table_from_xml
from app.ingest.split import IngestError, split_source
from app.model import (
    Aviso, Fonte, HeadingBlock, ParagraphBlock, Project, Run,
)
from app.modelo import demo_tables, load_modelo
from app.numbering import ne_coluna, renumber

TITULO_DMPL = "Demonstração das Mutações do Patrimônio Líquido"
ORIGEM_PERIODO = "Período"


_NUMERO_NE = re.compile(r"^\d+(?:\.\d+)?$")
# Quando a origem não traz o número na coluna NE, o modelo de referência indica a nota pelo rótulo da linha.
_NE_POR_ROTULO = {
    "BO": {"receitas correntes": "17.1", "receitas de capital": "17.2",
           "despesas correntes": "18.1", "despesas de capital": "18.2"},
    "DMPL": {"resultado do exercicio": "16"},
}


def _rotulo(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s*\([ivx]+\)\s*$", "", sem_acento.lower().replace("\xa0", " ").strip()).strip()


def marcar_ne(tipo: str, tabelas: list) -> None:
    """Registra em cada linha da coluna NE a nota citada (número de origem). O número exibido e o link
    são calculados depois, pela numeração própria do app (renumber)."""
    for indice, t in enumerate(tabelas):
        col = ne_coluna(t)
        if col is None:
            continue
        for row in t.rows:
            if row.role == "header" or len(row.cells) <= col:
                continue
            cel = row.cells[col]
            texto = cel.text.replace("\xa0", "").strip()
            rotulo = _rotulo(row.cells[0].text)
            if _NUMERO_NE.match(texto):
                cel.ne_ref = texto
            elif rotulo in _NE_POR_ROTULO.get(tipo, {}):
                cel.ne_ref = _NE_POR_ROTULO[tipo][rotulo]
            elif tipo == "BO" and indice == 1 and rotulo == "total":  # total das despesas -> nota 18
                cel.ne_ref = "18"


def _dmpl_tabela():
    tbl = demo_tables(load_modelo())[13]
    t = table_from_xml(tbl, "dmpl-tabela")
    for r in t.rows:
        if r.role != "header":
            for c in r.cells[2:]:
                c.text = ""
    marcar_ne("DMPL", [t])
    return t


def new_project() -> Project:
    return Project(
        id=uuid.uuid4().hex,
        criado_em=datetime.now(timezone.utc),
        dmpl_tabela=_dmpl_tabela(),
        dmpl_notas=[
            HeadingBlock(id="dmpl-h1", level=1, text=TITULO_DMPL, origem_numero="21"),
            ParagraphBlock(id="dmpl-p1", runs=[Run(text="")], pendencias=["Texto a cargo do contador"]),
        ],
    )


def ingest_source(filename: str, data: bytes) -> tuple[Fonte, list[Aviso]]:
    tipo = classify_filename(filename)
    if tipo is None:
        raise IngestError(
            f"Arquivo '{filename}' não reconhecido: o nome deve começar com BP_, DVP_, BO_, BF_ ou DFC_"
        )
    try:
        items = read_docx(bytes(data))
    except Exception as exc:  # qualquer falha de leitura = docx inválido
        raise IngestError(f"Arquivo '{filename}' não é um documento Word válido") from exc
    demo, rest = split_source(tipo, items)
    demo = [t.model_copy(update={"id": f"{tipo}-demo-{i}"}) for i, t in enumerate(demo, 1)]
    marcar_ne(tipo, demo)
    notas, avisos = parse_notes(tipo, rest)
    return Fonte(tipo=tipo, arquivo=filename, demo_tables=demo, notas=notas), avisos


def apply_source(project: Project, fonte: Fonte, avisos: list[Aviso]) -> Project:
    p = project.model_copy(deep=True)
    p.fontes[fonte.tipo] = fonte
    p.avisos = [a for a in p.avisos if a.origem not in (fonte.tipo, ORIGEM_PERIODO)]
    p.avisos += avisos
    detectado, av_periodo = detect_periodo(p.fontes)
    p.avisos += [a.model_copy(update={"origem": ORIGEM_PERIODO}) for a in av_periodo]
    p.periodo_detectado = detectado
    if p.periodo is None or not p.periodo_manual:
        p.periodo = detectado or p.periodo
    return renumber(p)
