from app.model import ORDEM_FONTES, Project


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
    for f in p.fontes.values():
        for t in f.demo_tables:
            t.numero = None
    p.dmpl_tabela.numero = None
    return p
