"""Detecção do trimestre a partir das datas encontradas nas origens."""
from __future__ import annotations

import re
from collections import Counter

from app.model import Aviso, Fonte, Periodo, TipoFonte

_DATA = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
_NOME = re.compile(r"_(\d{4})_(0[1-9]|1[0-2])(?!\d)")


def rotulo(p: Periodo) -> str:
    return f"{p.trimestre}º Trimestre de {p.ano}"


def _textos(f: Fonte):
    for b in f.notas:
        if b.kind == "table":
            for r in b.rows:
                for c in r.cells:
                    yield c.text
        elif b.kind == "paragraph":
            yield "".join(r.text for r in b.runs)
        else:
            yield b.text


def _voto(f: Fonte) -> tuple[Periodo, str] | None:
    datas = []
    for t in _textos(f):
        for d, m, a in _DATA.findall(t):
            if 1 <= int(m) <= 12 and 2000 <= int(a) <= 2100:
                datas.append((int(a), int(m), int(d)))
    if datas:
        a, m, d = max(datas)
        return Periodo(trimestre=(m - 1) // 3 + 1, ano=a), f"{d:02d}/{m:02d}/{a}"
    mm = _NOME.search(f.arquivo)
    if mm:
        a, m = int(mm.group(1)), int(mm.group(2))
        if not 2000 <= a <= 2100:
            return None
        return Periodo(trimestre=(m - 1) // 3 + 1, ano=a), f"{m:02d}/{a}"
    return None


def detect_periodo(fontes: dict[TipoFonte, Fonte]) -> tuple[Periodo | None, list[Aviso]]:
    votos = {t: v for t, f in fontes.items() if (v := _voto(f))}
    if not votos:
        return None, []
    cont = Counter((v[0].trimestre, v[0].ano) for v in votos.values())
    (tri, ano), _ = cont.most_common(1)[0]
    adotado = Periodo(trimestre=tri, ano=ano)
    avisos = []
    for tipo, (p, data) in votos.items():
        if p != adotado:
            avisos.append(Aviso(
                nivel="alerta", origem=tipo,
                mensagem=(f"{tipo} refere-se a {data} ({rotulo(p)}); "
                          f"período adotado: {rotulo(adotado)}"),
            ))
    return adotado, avisos
