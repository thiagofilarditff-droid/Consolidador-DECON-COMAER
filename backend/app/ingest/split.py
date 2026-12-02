from app.ingest.notes_parser import _CAPTION, _NOTA, _NUM, _TRAVESSAO
from app.ingest.reader import RawParagraph, RawTable
from app.model import TABELAS_DEMO, TableBlock, TipoFonte


class IngestError(Exception):
    pass


def split_source(tipo: TipoFonte, items: list) -> tuple[list[TableBlock], list]:
    n = TABELAS_DEMO[tipo]
    seen, idx_end = 0, None
    for i, it in enumerate(items):
        if isinstance(it, RawParagraph) and _parece_inicio_de_notas(it.text.strip()):
            break  # as notas começaram antes do último quadro: faltam quadros de demonstração
        if isinstance(it, RawTable):
            seen += 1
            if seen == n:
                idx_end = i
                break
    if idx_end is None:
        raise IngestError(
            f"{tipo}: esperado {n} quadros de demonstração antes das notas, encontrados {seen}"
        )
    demo = [it.block for it in items[: idx_end + 1] if isinstance(it, RawTable)]
    rest = list(items[idx_end + 1:])
    # pula "Fonte:" imediato e parágrafos vazios iniciais
    while rest and isinstance(rest[0], RawParagraph) and (
        not rest[0].text.strip() or rest[0].text.strip().startswith("Fonte:")
    ):
        rest.pop(0)
    return demo, rest


def _parece_inicio_de_notas(t: str) -> bool:
    if _NOTA.match(t) or _CAPTION.match(t):
        return True
    return len(t) <= 120 and bool(_TRAVESSAO.match(t) or _NUM.match(t))
