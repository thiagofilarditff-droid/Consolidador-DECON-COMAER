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
    escuro: str   # faixa do cabeçalho das tabelas das notas, etiqueta "Tabela N" e barra dos títulos
    tinta: str    # fundo leve das colunas AH e AV


PALETAS: dict[str, Paleta] = {
    "azul": Paleta("azul", "Azul e Branco (padrão)", "285F98", "FFFFFF", "DEEAF6", "000000", None, "2F5496", "2F5496", "1F3A73", "F1F5FB"),
    "verde": Paleta("verde", "Verde e Branco", "1E6B52", "FFFFFF", "DFF0E8", "000000", None, "1E6B52", "1E6B52", "174F3D", "EEF6F2"),
    "grafite": Paleta("grafite", "Grafite e Branco", "3A3F47", "FFFFFF", "E6E8EB", "000000", None, "3A3F47", "3A3F47", "2A313C", "F1F3F5"),
}
