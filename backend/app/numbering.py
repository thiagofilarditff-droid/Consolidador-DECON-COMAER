from app.model import ORDEM_FONTES, Project


def ne_coluna(t) -> int | None:
    """Índice da coluna "NE" (cabeçalho nas primeiras linhas), ou None."""
    for r in t.rows[:3]:
        for i, c in enumerate(r.cells):
            if c.text.strip() == "NE":
                return i
    return None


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
