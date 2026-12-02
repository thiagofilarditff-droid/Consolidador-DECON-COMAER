from dataclasses import dataclass


@dataclass(frozen=True)
class Paleta:
    id: str
    nome: str
    demo_header_fill: str
    demo_header_text: str
    note_header_fill: str
    note_header_text: str
    total_fill: str | None
    border_color: str
    accent: str


PALETAS: dict[str, Paleta] = {
    "azul": Paleta("azul", "Azul e Branco (padrão)", "285F98", "FFFFFF", "DEEAF6", "000000", None, "2F5496", "2F5496"),
    "verde": Paleta("verde", "Verde e Branco", "1E6B52", "FFFFFF", "DFF0E8", "000000", None, "1E6B52", "1E6B52"),
    "grafite": Paleta("grafite", "Grafite e Branco", "3A3F47", "FFFFFF", "E6E8EB", "000000", None, "3A3F47", "3A3F47"),
}
