import re
from pathlib import PurePath

from app.model import TipoFonte

_PREFIXOS: list[tuple[re.Pattern, TipoFonte]] = [
    (re.compile(r"^BP_", re.I), "BP"),
    (re.compile(r"^DVP_", re.I), "DVP"),
    (re.compile(r"^BO_", re.I), "BO"),
    (re.compile(r"^BF_", re.I), "BF"),
    (re.compile(r"^DFC_", re.I), "DFC"),
]


def classify_filename(name: str) -> TipoFonte | None:
    base = PurePath(name.replace("\\", "/")).name
    if not base.lower().endswith(".docx"):
        return None
    base = re.sub(r"^[0-9a-f]{6,}-", "", base, flags=re.I)
    for pat, tipo in _PREFIXOS:
        if pat.match(base):
            return tipo
    return None
