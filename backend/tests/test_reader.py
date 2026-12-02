from app.ingest.reader import RawParagraph, RawTable, read_docx


def test_bp_counts(fontes):
    items = read_docx(fontes["BP"])
    assert sum(isinstance(i, RawTable) for i in items) == 27
    assert items[0].text == "Balanço Patrimonial"


def test_bo_without_styles_reads(fontes):
    items = read_docx(fontes["BO"])
    assert sum(isinstance(i, RawTable) for i in items) == 12


def test_bold_marker_paragraph_keeps_newline(fontes):
    texts = [i.text for i in read_docx(fontes["BP"]) if isinstance(i, RawParagraph)]
    assert any(t.startswith("**Bens Móveis**\n") for t in texts)


def test_table_cells_and_roles(fontes):
    t = next(i for i in read_docx(fontes["BP"]) if isinstance(i, RawTable)).block
    assert [c.text for c in t.rows[0].cells] == ["ATIVO", "NE", "2026", "2025"]
    assert t.rows[0].role == "header"
    assert t.rows[1].cells[0].text == "Ativo Circulante" and t.rows[1].role == "total"
    assert len(t.widths) == 4
