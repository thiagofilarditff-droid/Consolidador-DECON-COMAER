"""Modelos de dados (fonte única dos tipos; espelhados em frontend/src/types.ts)."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

TipoFonte = Literal["BP", "DVP", "BO", "BF", "DFC"]
ORDEM_FONTES: tuple[TipoFonte, ...] = ("BP", "DVP", "BO", "BF", "DFC")
TABELAS_DEMO: dict[TipoFonte, int] = {"BP": 5, "DVP": 1, "BO": 4, "BF": 1, "DFC": 1}
Paleta = Literal["azul", "verde", "grafite"]
UNIDADE = "R$ milhares"
VERSAO = 2  # 2: coluna NE com ne_ref/link e títulos com origem_numero


class Run(BaseModel):
    text: str
    bold: bool = False
    italic: bool = False


class Cell(BaseModel):
    text: str
    bold: bool = False
    italic: bool = False
    align: Literal["left", "center", "right"] = "left"
    indent: int = 0
    span: int = 1
    vmerge: Literal["restart", "continue"] | None = None
    ne_ref: str | None = None   # coluna NE: número de origem da nota citada (ex.: "17.1"); o texto é recalculado
    link: str | None = None     # id do título da nota para onde o número aponta


class Row(BaseModel):
    role: Literal["header", "total", "body"]
    cells: list[Cell]


class TableBlock(BaseModel):
    kind: Literal["table"] = "table"
    id: str
    caption: str | None = None
    fonte: str | None = None
    widths: list[int]
    rows: list[Row]
    numero: int | None = None


class HeadingBlock(BaseModel):
    kind: Literal["heading"] = "heading"
    id: str
    level: Literal[1, 2]
    text: str
    numero: str | None = None
    origem_numero: str | None = None  # número que o título tinha no arquivo de origem (ex.: "17.1")


class ParagraphBlock(BaseModel):
    kind: Literal["paragraph"] = "paragraph"
    id: str
    runs: list[Run]
    pendencias: list[str] = []


Block = Annotated[HeadingBlock | ParagraphBlock | TableBlock, Field(discriminator="kind")]


class Aviso(BaseModel):
    nivel: Literal["info", "alerta", "erro"]
    origem: str
    mensagem: str
    block_id: str | None = None


class Periodo(BaseModel):
    trimestre: int = Field(ge=1, le=4)
    ano: int = Field(ge=2000, le=2100)


class Fonte(BaseModel):
    tipo: TipoFonte
    arquivo: str
    demo_tables: list[TableBlock]
    notas: list[Block]


class Project(BaseModel):
    versao: int = 1  # projetos salvos antes da versão 2 não trazem este campo
    id: str
    criado_em: datetime
    salvo_em: datetime | None = None
    periodo: Periodo | None = None
    periodo_detectado: Periodo | None = None
    periodo_manual: bool = False
    paleta: Paleta = "azul"
    fontes: dict[TipoFonte, Fonte] = {}
    dmpl_tabela: TableBlock
    dmpl_notas: list[Block]
    avisos: list[Aviso] = []
