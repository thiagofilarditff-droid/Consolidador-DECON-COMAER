"""Acesso ao arquivo modelo (assets/modelo.docx)."""
from __future__ import annotations

from pathlib import Path

import docx
from docx.oxml.ns import qn

MODELO_PATH = Path(__file__).parent / "assets" / "modelo.docx"


def load_modelo() -> docx.document.Document:
    return docx.Document(str(MODELO_PATH))


def style_name(p_el, doc) -> str:
    from docx.text.paragraph import Paragraph

    st = Paragraph(p_el, doc).style
    return st.name if st is not None else ""


def paragraph_text(p_el) -> str:
    from app.ingest.reader import paragraph_runs

    return "".join(r.text for r in paragraph_runs(p_el))


def body_children(doc) -> list:
    return [el for el in doc.element.body.iterchildren() if el.tag != qn("w:sectPr")]


def demo_tables(doc) -> list:
    """As tabelas entre o título 'DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS' e 'Base de Preparação…'."""
    inicio = fim = None
    kids = body_children(doc)
    for i, el in enumerate(kids):
        if el.tag != qn("w:p"):
            continue
        if style_name(el, doc) != "Heading 1":
            continue
        t = paragraph_text(el).strip()
        if inicio is None and t == "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS":
            inicio = i
        elif inicio is not None and t.startswith("Base de Preparação"):
            fim = i
            break
    assert inicio is not None and fim is not None, "zona das demonstrações não localizada no modelo"
    tbls = [el for el in kids[inicio:fim] if el.tag == qn("w:tbl")]
    assert len(tbls) == 14, f"esperadas 14 tabelas de demonstração no modelo, achadas {len(tbls)}"
    return tbls
