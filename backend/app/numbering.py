from app.model import ORDEM_FONTES, VERSAO, Project
from app.ne import marcar_ne


def _migrar(p: Project, ordem: list) -> None:
    """Projeto salvo no navegador por uma versão anterior: deduz, da posição, o número que cada título tinha na
    origem e o que cada linha da coluna NE citava (o texto dessa coluna ainda é o número da origem)."""
    n1 = n2 = 0
    for blocos in ordem:
        for b in blocos:
            if b.kind != "heading":
                continue
            if b.level == 1:
                n1, n2 = n1 + 1, 0
                b.origem_numero = b.origem_numero or str(n1)
            else:
                n2 += 1
                b.origem_numero = b.origem_numero or f"{n1}.{n2}"
    for tipo, f in p.fontes.items():
        marcar_ne(tipo, f.demo_tables)
    marcar_ne("DMPL", [p.dmpl_tabela])
    p.versao = VERSAO


def renumber(project: Project) -> Project:
    p = project.model_copy(deep=True)
    n1 = n2 = tab = 0
    ordem = [p.fontes[t].notas for t in ORDEM_FONTES if t in p.fontes] + [p.dmpl_notas]
    for blocos in ordem:
        for b in blocos:
            if b.kind == "heading":
                if b.level == 1:
                    n1 += 1
                    n2 = 0
                    b.numero = str(n1)
                else:
                    n2 += 1
                    b.numero = f"{n1}.{n2}"
            elif b.kind == "table":
                tab += 1
                b.numero = tab
    if p.versao < VERSAO:
        _migrar(p, ordem)
    por_origem = {}
    for blocos in ordem:
        for b in blocos:
            if b.kind == "heading" and b.origem_numero:
                por_origem.setdefault(b.origem_numero, b)
    tabelas_demo = [t for f in p.fontes.values() for t in f.demo_tables] + [p.dmpl_tabela]
    for t in tabelas_demo:
        t.numero = None
        for row in t.rows:
            for cel in row.cells:
                if cel.ne_ref:  # número e link seguem a numeração das notas deste documento
                    alvo = por_origem.get(cel.ne_ref)
                    cel.text = alvo.numero if alvo else ""
                    cel.link = alvo.id if alvo else None
    return p
