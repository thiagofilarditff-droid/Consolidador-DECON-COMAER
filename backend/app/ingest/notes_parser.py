"""Converte os itens de nota de uma origem em blocos (títulos, parágrafos, tabelas)."""
from __future__ import annotations

import re

from app.ingest.reader import RawParagraph, RawTable
from app.model import (
    Aviso, Block, HeadingBlock, ParagraphBlock, Run, TableBlock, TipoFonte,
)

TITULO_OVERRIDE = {("DVP", "Nota explicativa da DVP"): "Resultado Patrimonial do Exercício"}

_DESCARTAR = re.compile(r"^Notas Explicativas às Demonstrações Contábeis\b")
_NOTA = re.compile(r"^Nota Explicativa\s+(\d+)\s*:\s*(.+)$")
_TRAVESSAO = re.compile(r"^(\d{1,2})\s*[—–-]\s*(.+)$")
_SUB = re.compile(r"^(\d+)\.(\d+)\.?\s+(.+)$")
_NUM = re.compile(r"^(\d+)\.\s+(.+)$")
_NEGRITO = re.compile(r"^\*\*(.+?)\*\*\s*(\n(.*))?$", re.S)
_CAPTION = re.compile(r"^Tabela\s+(\d+|X+)\s*[:—–-]\s*(.+)$", re.I)
_UNIDADE = re.compile(r"^(R\$ milhares|Valores na unidade do arquivo de origem)$")
_PEND = [
    re.compile(r"\[Pendente[^\]]*\]"),
    re.compile(r"\[informar[^\]]*\]"),
    re.compile(r"\bX{3,}\b"),
    re.compile(r"Texto sujeito a ratificação pelo contador"),
]
_REFS = [
    re.compile(r"\bNota(?:\s+Explicativa)?\s*(?:n[º°o.]*\s*)?\d+"),
    re.compile(r"\b[Tt]abela\s+\d+"),
]


def _cut_runs(runs: list[Run], cut: int) -> list[Run]:
    out: list[Run] = []
    for r in runs:
        if cut >= len(r.text):
            cut -= len(r.text)
            continue
        out.append(Run(text=r.text[cut:], bold=r.bold, italic=r.italic))
        cut = 0
    return out


def parse_notes(tipo: TipoFonte, items: list) -> tuple[list[Block], list[Aviso]]:
    blocks: list[Block] = []
    avisos: list[Aviso] = []
    seq = 0
    last_l1: int | None = None
    pending_caption: str | None = None
    prev_was_table = False

    def nid() -> str:
        nonlocal seq
        seq += 1
        return f"{tipo}-{seq}"

    def heading(level: int, text: str, origem: str | None = None):
        blocks.append(HeadingBlock(id=nid(), level=level, text=text.strip(), origem_numero=origem))

    def paragraph(runs: list[Run]):
        text = "".join(r.text for r in runs)
        pend = [m.group(0) for p in _PEND for m in p.finditer(text)]
        bid = nid()
        blocks.append(ParagraphBlock(id=bid, runs=runs, pendencias=pend))
        for p in _REFS:
            for m in p.finditer(text):
                avisos.append(Aviso(
                    nivel="alerta", origem=tipo, block_id=bid,
                    mensagem=f"Referência a número no texto: '{m.group(0)}' — conferir com a nova numeração",
                ))

    for it in items:
        if isinstance(it, RawTable):
            t: TableBlock = it.block.model_copy(update={"id": nid(), "caption": pending_caption})
            if pending_caption is None:
                avisos.append(Aviso(nivel="alerta", origem=tipo, block_id=t.id, mensagem="Tabela sem título"))
            pending_caption = None
            blocks.append(t)
            prev_was_table = True
            continue

        t_ = it.text.strip()
        was_table, prev_was_table = prev_was_table, False
        if not t_ or _DESCARTAR.match(t_) or _UNIDADE.match(t_):
            prev_was_table = was_table if not t_ else False
            continue
        if was_table and t_.startswith("Fonte:"):
            blocks[-1] = blocks[-1].model_copy(update={"fonte": t_})
            continue

        m = _NOTA.match(t_)
        if m:
            n, title = int(m.group(1)), m.group(2)
            if n == last_l1:
                heading(2, title)
                avisos.append(Aviso(nivel="info", origem=tipo, block_id=blocks[-1].id,
                                    mensagem="Título de nota repetido convertido em subtítulo"))
            else:
                heading(1, title, str(n))
                last_l1 = n
            continue
        m = _TRAVESSAO.match(t_)
        if m and len(t_) <= 120:
            title = TITULO_OVERRIDE.get((tipo, m.group(2).strip()), m.group(2))
            heading(1, title, m.group(1))
            last_l1 = int(m.group(1))
            continue
        m = _SUB.match(t_)
        if m and len(t_) <= 120 and last_l1 is not None and int(m.group(1)) == last_l1:
            heading(2, m.group(3), f"{m.group(1)}.{m.group(2)}")
            continue
        m = _NUM.match(t_)
        if (m and len(t_) <= 120 and not t_.endswith(".")
                and (last_l1 is None or int(m.group(1)) == last_l1 + 1)):
            heading(1, m.group(2), m.group(1))
            last_l1 = int(m.group(1))
            continue
        m = _NEGRITO.match(it.text)
        if m and len(m.group(1)) <= 120:
            heading(2, m.group(1))
            if m.group(3) and m.group(3).strip():
                rest = _cut_runs(it.runs, m.start(3))
                if rest:
                    paragraph(rest)
            continue
        m = _CAPTION.match(t_)
        if m:
            pending_caption = m.group(2).strip()
            continue
        paragraph(it.runs)

    return blocks, avisos
