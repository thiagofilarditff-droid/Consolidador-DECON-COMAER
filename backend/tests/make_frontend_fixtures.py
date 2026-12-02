"""Gera frontend/tests/fixtures/{projeto,estatico,vazio}.json a partir das amostras (rodar uma vez)."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from app.ingest.builder import apply_source, ingest_source, new_project  # noqa: E402
from app.ingest.template_static import static_preview_blocks  # noqa: E402

NOMES = ["BP_e_Notas_Explicativas_2026.docx", "DVP_COMAER_2026_4.docx", "BO_SUCONT_2_2026_com_tabelas.docx",
         "BF_e_Nota_2026_09.docx", "DFC_e_Nota_2026_10.docx"]
destino = RAIZ / "frontend" / "tests" / "fixtures"
destino.mkdir(parents=True, exist_ok=True)
p = new_project()
(destino / "vazio.json").write_text(p.model_dump_json(), encoding="utf8")
for n in NOMES:
    f = RAIZ / "backend" / "tests" / "fixtures" / "fontes" / n
    fonte, av = ingest_source(n, f.read_bytes())
    p = apply_source(p, fonte, av)
(destino / "projeto.json").write_text(p.model_dump_json(), encoding="utf8")
(destino / "estatico.json").write_text(
    json.dumps({k: [json.loads(b.model_dump_json()) for b in v] for k, v in static_preview_blocks().items()}),
    encoding="utf8")
print("ok", {f.name: f.stat().st_size for f in destino.iterdir()})
