"""Coluna NE das demonstrações: qual nota cada linha cita (o número exibido vem da numeração das notas)."""
import re
import unicodedata

def ne_coluna(t) -> int | None:
    """Índice da coluna "NE" (cabeçalho nas primeiras linhas), ou None."""
    for r in t.rows[:3]:
        for i, c in enumerate(r.cells):
            if c.text.strip() == "NE":
                return i
    return None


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
