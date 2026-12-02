# Consolidador DECON-COMAER — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aplicativo web que recebe os arquivos Word das demonstrações (BP, DVP, BO, BF, DFC), monta as Notas Explicativas do COMAER sobre o "arquivo modelo para criação das notas", mostra uma prévia editável, salva as edições e exporta um único `.docx`.

**Architecture:** O app roda localmente e publicado na **Vercel**. Como as funções da Vercel não guardam arquivos entre requisições, o **backend é sem estado**. A função Python (FastAPI) tem só duas tarefas: (1) ler um `.docx` de origem e devolver os blocos em JSON (título, parágrafo e tabela); (2) receber o projeto em JSON e devolver o `.docx` final. O **projeto e as edições ficam no navegador** do usuário (IndexedDB): "Salvar alterações" grava ali, e "Baixar Word" envia o projeto salvo para a geração. O frontend (React/Vite) é publicado como site estático. Numeração e montagem ficam no backend, que é a fonte única dessas regras. A exportação parte do `.docx` modelo, mantém intactas as partes fixas (capa, siglas, apresentação, base de preparação), troca o trimestre, substitui as tabelas das demonstrações nos "slots" do modelo, reescreve as notas e gera Sumário e Lista de Tabelas com hiperlinks. A paleta de cores é aplicada a todas as tabelas no momento da exportação.

**Tech Stack:** Python 3.12 (runtime Python da Vercel), FastAPI, python-docx + lxml, pydantic v2, pytest + httpx; uvicorn só para rodar localmente. Frontend: Vite + React 18 + TypeScript, `idb-keyval` (IndexedDB), vitest + @testing-library/react + `fake-indexeddb`. Playwright (já instalado no ambiente) para o teste ponta a ponta. Deploy: Vercel (site estático + função Python em `api/index.py`).

**Spec:** Instruções do usuário nesta sessão (resumidas em "Especificação" abaixo), o arquivo modelo `tests/fixtures/modelo.docx` e os 5 arquivos de origem em `tests/fixtures/fontes/`.

---

## Especificação (resumo fiel do pedido)

1. **Capa e página 2:** muda somente o trimestre, que segue o trimestre dos arquivos anexados. O trimestre também aparece no cabeçalho das páginas (`header1-3.xml`: "… – COMAER – 3º Trimestre de 2026").
2. **Sumário e Lista de Tabelas:** gerados pelo app, com hiperlinks.
3. **Lista de Siglas, Apresentação e "Base de Preparação… / Resumo dos Principais Critérios…":** não mudam.
4. **Demonstrações (págs. 10–20):** mesma ordem do modelo. As tabelas diagramadas vêm dos arquivos:
   - `BP_e_Notas_Explicativas_*`: Balanço Patrimonial (Ativo e Passivo), Quadro de Ativos e Passivos Financeiros e Permanente, Quadro de Compensações e Demonstrativo do Superávit/Déficit Financeiro. Total de 5 tabelas.
   - `DVP_COMAER_*`: Demonstração das Variações Patrimoniais. 1 tabela.
   - `BO_SUCONT_2_*`: Balanço Orçamentário (receitas), Despesas Orçamentárias, Execução de RPNP e Execução de RPP e RPNP Liquidados. 4 tabelas.
   - `BF_e_Nota*`: Balanço Financeiro. 1 tabela.
   - `DFC_e_Nota_*`: Demonstração dos Fluxos de Caixa. 1 tabela.
   - **DMPL:** repete o quadro do modelo com os valores em branco, para o contador preencher.
5. **Notas Explicativas (a partir da pág. 25 do modelo):** na ordem BP → DVP → BO → BF → DFC → DMPL, com o texto de cada arquivo que vem depois da(s) demonstração(ões) diagramada(s). **O texto não é alterado.** O app numera as notas e as tabelas por conta própria e ignora a numeração das origens.
6. **Nota da DMPL:** recebe só o título "Demonstração das Mutações do Patrimônio Líquido" (numerado pelo app, 21 no exemplo). O corpo fica em branco para o contador preencher.
7. **Prévia:** uma aba mostra a prévia do arquivo pronto, com campos editáveis. O usuário **salva** as alterações, e só depois o arquivo fica disponível para download em Word.
8. **Design:** três **paletas de cores** para as demonstrações e as tabelas. Cada paleta é aplicada de forma uniforme a todos os quadros e tabelas. A padrão, que o usuário vê ao abrir o app, é a azul e branco do arquivo modelo.
9. **Unidade:** todas as demonstrações e tabelas são em **R$ milhares**.
10. **Execução:** roda localmente e publicado na Vercel. O repositório é público, e os arquivos de exemplo podem ser versionados.
11. **Título da nota 16:** "Resultado Patrimonial do Exercício", substituindo "Nota explicativa da DVP".

## Global Constraints

- O texto dos parágrafos de origem é copiado sem alteração, com negrito, itálico e quebras de linha preservados. As únicas transformações permitidas são as regras deste plano: números de nota e de tabela, prefixo "Nota Explicativa N:", legenda "Tabela N:", a linha de cabeçalho espúria da DFC e o marcador `**…**`.
- Legenda das tabelas na saída: `Tabela {n} — {título}`, com travessão `—` (U+2014), como no modelo.
- Numeração das notas: `{n}.` para nível 1 e `{n}.{m}.` para nível 2, contínua de 1 a N na ordem BP, DVP, BO, BF, DFC, DMPL.
- Trimestre: formato `{t}º Trimestre de {aaaa}`, com `º` (U+00BA).
- O padrão de rótulo de trimestre `[1-4]º Trimestre de \d{4}` é substituído apenas na capa e nos cabeçalhos `word/header*.xml`, nunca no corpo das notas.
- Paleta padrão: `azul`. Paletas válidas: `azul` ("Azul e Branco (padrão)"), `verde` ("Verde e Branco") e `grafite` ("Grafite e Branco").
- A unidade exibida em toda tabela é sempre `R$ milhares`. A linha de unidade das origens é descartada.
- O backend não guarda estado: nada é gravado em disco no servidor. O limite de requisição/resposta das funções da Vercel é **4,5 MB**, por isso o upload é **um arquivo por requisição**.
- Interface do usuário inteiramente em português do Brasil.
- O download fica bloqueado enquanto houver alterações não salvas ou faltar algum dos 5 arquivos de origem. O botão envia o projeto **salvo** (o do IndexedDB), não o estado em edição.
- O modelo `.docx` é empacotado em `backend/app/assets/modelo.docx`. Nenhum dado fixo do modelo (capa, siglas, apresentação) é reescrito à mão no código.

## Review Focus

1. **Arquivo fora do padrão ou inválido** (nome desconhecido, `.docx` corrompido, PDF): esse arquivo recebe uma mensagem clara (422) e os demais continuam carregados, sem erro 500. Um arquivo de tipo já carregado substitui o anterior, depois de confirmação. Os testes ficam nas Tasks 6 e 9.
2. **Períodos divergentes entre as origens** (nas amostras, a DFC é de 31/10/2026 e as demais de 30/09/2026): o app sugere o trimestre da maioria, mostra um alerta citando a fonte divergente e permite ao usuário escolher. O teste fica na Task 4.
3. **Origem com quantidade de quadros de demonstração diferente da esperada** (por exemplo, BP com 4 tabelas): gera um erro de ingestão para aquele arquivo, nunca uma exportação silenciosamente errada. O teste fica na Task 2.
4. **Edição com quebras de linha, `&`, `<` ou texto colado do Word/HTML:** é salva como texto puro e exportada com XML válido, com as quebras convertidas em `<w:br/>`. Os testes ficam nas Tasks 7 e 10.
5. **Limites e armazenamento da Vercel e do navegador:** upload acima de 4 MB recebe a mensagem "Arquivo acima de 4 MB". O JSON do projeto e o `.docx` gerado ficam abaixo de 4,5 MB. Sem IndexedDB, o app funciona em memória e mostra um aviso. Os testes ficam nas Tasks 6, 8 e 9.

Referências cruzadas no texto ("Nota n° 8", "Tabela 22") não são alteradas, mas geram avisos para conferência (teste na Task 3).

---

## Achados sobre os arquivos de exemplo (base das regras de parsing)

Todos os parágrafos de origem usam o estilo `Normal`, ou nenhum estilo (no BO). Por isso, títulos e legendas são **reconhecidos pelo texto**, não pelo estilo.

| Origem | Tabelas de demonstração | Início das notas | Formato dos títulos | Formato das legendas |
|---|---|---|---|---|
| BP | 5 | `Nota Explicativa 1: Caixa e Equivalente de Caixa` | `Nota Explicativa N: título`; subtítulo como `**Bens Móveis**\n<texto>` no mesmo parágrafo; `Nota Explicativa 15:` aparece **duas vezes** (a segunda vira nível 2) | `Tabela 1: …` e `Tabela 9 — …` |
| DVP | 1 | `16 — Nota explicativa da DVP` | `N — título`; listas `1. Desvalorização…` são **parágrafos**, não títulos | `Tabela 22 — …` |
| BO | 4 | `17. Execução Orçamentária da Receita` | `N. título`, `N.M. título` | `Tabela XX — …` |
| BF | 1 | `19. Resultado Financeiro do Exercício` | `N. título` | `Tabela 33 — …` |
| DFC | 1 | linha espúria `Notas Explicativas às Demonstrações Contábeis – COMAER – Outubro de 2026 / …` (descartar), depois `20. Geração Líquida…` | `N. título`, `N.M. título` | `Tabela 34 – …` (meia-risca) |

**Verificação global:** BP (15 notas de nível 1 e 22 tabelas) + DVP (1 e 2) + BO (2 e 8) + BF (1 e 1) + DFC (1 e 1) + DMPL (1 e 0) resultam em **21 notas e 34 tabelas**, exatamente como no modelo. Esses números são as asserções centrais dos testes.

Outros achados:
- Unidade: linha `R$ milhares` antes da tabela, às vezes ausente. A DVP traz `Valores na unidade do arquivo de origem`. Por decisão do usuário, tudo é R$ milhares, então essas linhas são descartadas.
- A tabela é seguida de uma linha `Fonte: SIAFI` ou `Fonte: SIAFI.`.
- Marcadores de pendência: `[Pendente: …]`, `[informar …]`, `XXXX`, `Texto sujeito a ratificação pelo contador.`
- Modelo: 9 seções. A 6ª (Despesas Orçamentárias, RPNP e RPP) e a 8ª (DMPL) estão em paisagem. A zona das demonstrações tem **14 tabelas**, nesta ordem: BP×5, DVP×1, BO×2 (receitas e despesas), RPNP×1, RPP×1, BF×2 (ingressos e dispêndios), DFC×1, DMPL×1. Os títulos do modelo usam bookmarks `_Toc…` e o sumário é o campo `TOC \o "1-2" \h \z \u`. A lista de tabelas é o campo `TOC \h \z \c "Tabela"` sobre campos `SEQ Tabela \* ARABIC`.
- As cores do modelo são `285F98` e `305496` no cabeçalho das demonstrações, `DEEAF6`/`DAE9F8` no cabeçalho das tabelas das notas e `2F5496` na cor de destaque.

---

## Estrutura de arquivos

```
vercel.json                 # build do frontend, função Python, rewrites
requirements.txt            # dependências da função (fastapi, python-docx, lxml, pydantic, python-multipart)
api/index.py                # entrada da Vercel: `from app.main import app` (com backend/ no sys.path)
backend/
  pyproject.toml
  app/
    main.py                 # cria FastAPI com as rotas /api (localmente também serve frontend/dist)
    api.py                  # rotas sem estado
    model.py                # modelos pydantic (fonte única dos tipos)
    numbering.py            # renumber(project)
    assets/modelo.docx
    ingest/
      reader.py             # .docx -> list[RawItem] (parágrafos com runs, tabelas)
      classify.py           # nome do arquivo -> tipo
      split.py              # separa tabelas de demonstração x itens das notas
      notes_parser.py       # RawItem[] -> Block[] (títulos, legendas, tabelas, pendências, refs)
      periodo.py            # detecção de trimestre
      builder.py            # novo projeto, ingestão de uma fonte, detecção de período
      template_static.py    # extrai blocos somente leitura do modelo para a prévia
    export/
      ooxml.py              # helpers: parágrafo, run, br, bookmark, hyperlink, campos, troca de texto entre runs
      themes.py             # PALETAS
      tables.py             # TableBlock -> <w:tbl> com a paleta
      toc.py                # sumário e lista de tabelas
      template.py           # localiza âncoras/zonas no modelo
      exporter.py           # export_docx(project) -> bytes
  tests/
    fixtures/modelo.docx
    fixtures/fontes/{BP_e_Notas_Explicativas_2026,DVP_COMAER_2026_4,BO_SUCONT_2_2026_com_tabelas,BF_e_Nota_2026_09,DFC_e_Nota_2026_10}.docx
    conftest.py             # fixtures: paths, project_completo
    test_reader.py test_classify_split.py test_notes_parser.py test_periodo.py
    test_builder.py test_api.py test_tables_paletas.py test_exporter.py
frontend/
  package.json vite.config.ts tsconfig.json index.html
  src/
    types.ts                # espelho manual de app/model.py
    api.ts
    App.tsx                 # abas + barra (Salvar / Baixar Word)
    storage.ts              # IndexedDB via idb-keyval, com fallback em memória
    state.ts                # useProject(): projeto, dirty, salvar
    tabs/ArquivosTab.tsx
    tabs/PreviaTab.tsx
    tabs/DesignTab.tsx
    preview/BlockView.tsx
    preview/TableView.tsx
    preview/Editable.tsx    # contentEditable texto-puro
    styles/paletas.css
  tests/*.test.tsx
  e2e/smoke.spec.ts
README.md
```

## Modelo de dados (`backend/app/model.py`, espelhado em `frontend/src/types.ts`)

```python
TipoFonte = Literal["BP", "DVP", "BO", "BF", "DFC"]
ORDEM_FONTES: tuple[TipoFonte, ...] = ("BP", "DVP", "BO", "BF", "DFC")
TABELAS_DEMO: dict[TipoFonte, int] = {"BP": 5, "DVP": 1, "BO": 4, "BF": 1, "DFC": 1}
Paleta = Literal["azul", "verde", "grafite"]

class Run(BaseModel):        text: str; bold: bool = False; italic: bool = False
class Cell(BaseModel):       text: str; bold: bool = False; italic: bool = False
                             align: Literal["left","center","right"] = "left"
                             indent: int = 0            # twips (w:ind/@w:left), 0 se ausente
                             span: int = 1              # gridSpan
                             vmerge: Literal["restart","continue"] | None = None
class Row(BaseModel):        role: Literal["header","total","body"]; cells: list[Cell]
class TableBlock(BaseModel): kind: Literal["table"] = "table"; id: str
                             caption: str | None = None   # título sem "Tabela N —"
                             fonte: str | None = None     # unidade é sempre "R$ milhares" (constante UNIDADE)
                             widths: list[int]            # twips, de w:tblGrid
                             rows: list[Row]; numero: int | None = None   # calculado
class HeadingBlock(BaseModel):   kind: Literal["heading"] = "heading"; id: str
                                 level: Literal[1, 2]; text: str; numero: str | None = None  # "17" / "17.1"
class ParagraphBlock(BaseModel): kind: Literal["paragraph"] = "paragraph"; id: str
                                 runs: list[Run]; pendencias: list[str] = []
Block = Annotated[HeadingBlock | ParagraphBlock | TableBlock, Field(discriminator="kind")]

class Aviso(BaseModel):  nivel: Literal["info","alerta","erro"]; origem: str; mensagem: str; block_id: str | None = None
class Periodo(BaseModel): trimestre: int = Field(ge=1, le=4); ano: int = Field(ge=2000, le=2100)
class Fonte(BaseModel):  tipo: TipoFonte; arquivo: str; demo_tables: list[TableBlock]; notas: list[Block]
class Project(BaseModel):
    id: str; criado_em: datetime; salvo_em: datetime | None = None
    periodo: Periodo | None = None; periodo_detectado: Periodo | None = None
    paleta: Paleta = "azul"
    fontes: dict[TipoFonte, Fonte] = {}
    dmpl_tabela: TableBlock          # quadro do modelo com valores limpos
    dmpl_notas: list[Block]          # [Heading(level=1,"Demonstração das Mutações do Patrimônio Líquido"), Paragraph(vazio, pendencias=["Texto a cargo do contador"])]
    avisos: list[Aviso] = []
```

O `Project` não é gravado no servidor: o backend o cria e devolve, e o navegador o guarda. `UNIDADE = "R$ milhares"`. Os IDs dos blocos são estáveis (`f"{tipo}-{indice}"`, `dmpl-…`), para que a prévia consiga apontar avisos e pendências.

---

### Task 1: Scaffold do backend, fixtures e leitor de `.docx`

**Files:**
- Create: `backend/pyproject.toml`, `backend/app/__init__.py`, `backend/app/model.py`, `backend/app/ingest/__init__.py`, `backend/app/ingest/reader.py`, `backend/app/assets/modelo.docx`, `backend/tests/conftest.py`, `backend/tests/test_reader.py`, `backend/tests/fixtures/...`, `.gitignore` (`data/`, `node_modules/`, `dist/`, `__pycache__/`, `.venv/`)

**Interfaces:**
- Produces:
  - `RawParagraph(text: str, runs: list[Run])` e `RawTable(block: TableBlock)`. Em `RawParagraph`, cada `w:br` vira `"\n"` em `text` e no run.
  - `read_docx(path_or_bytes) -> list[RawParagraph | RawTable]`, na ordem do corpo e ignorando `w:sectPr`.
  - `table_from_xml(tbl_el, id: str) -> TableBlock`, que lê `widths` de `w:tblGrid/w:gridCol/@w:w`. Em cada célula: `span` vem de `gridSpan`, `vmerge` de `vMerge` (sem `@val` = `"continue"`), `align` de `w:jc`, `indent` de `w:ind/@w:left`, e `bold` é verdadeiro se **algum** run com texto tiver `w:b` sem `w:val` ou com `w:val` diferente de `0` ou `false`.
  - `infer_row_role(row_el, idx) -> "header" | "total" | "body"`: `header` se alguma célula tiver `shd/@fill` diferente de `auto`/`FFFFFF` **e** `idx` < 3, ou se `idx == 0` e nenhuma célula da linha for numérica. `total` se o texto da 1ª célula casar `^(TOTAL|Total|SUBTOTAL|Subtotal)\b` ou terminar em `\([IVX]+\)`, ou for todo em maiúsculas com ≥ 4 letras. Caso contrário, `body`.
- Fixtures: copiar `/root/.claude/uploads/a26348a1-cbff-5555-8d32-cfb7d9d9fe66/ec269e5c-arquivo_modelo_para_cria__o_das_notas.docx` para `tests/fixtures/modelo.docx` **e** para `app/assets/modelo.docx`. Copiar os 5 uploads da mesma pasta (`ddedbd38-BF_e_Nota_2026_09.docx`, `a8925fa9-BO_SUCONT_2_2026_com_tabelas.docx`, `a6c46f53-BP_e_Notas_Explicativas_2026.docx`, `ce7858d3-DFC_e_Nota_2026_10.docx`, `8a1203c6-DVP_COMAER_2026_4.docx`) para `tests/fixtures/fontes/`, **removendo o prefixo hexadecimal**.

- [ ] **Step 1: Escrever os testes**

```python
def test_bp_counts(fontes):
    items = read_docx(fontes["BP"])
    assert sum(isinstance(i, RawTable) for i in items) == 27
    assert items[0].text == "Balanço Patrimonial"

def test_bo_without_styles_reads(fontes):            # parágrafos do BO não têm estilo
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
```

- [ ] **Step 2:** Rodar `cd backend && pytest tests/test_reader.py -v` e confirmar que FALHA (módulo inexistente).
- [ ] **Step 3:** Implementar `model.py` (completo, conforme a seção "Modelo de dados") e `reader.py`. Usar `docx.Document(...).element.body.iterchildren()` e lxml com `qn()`.
- [ ] **Step 4:** Rodar `pytest -v` e confirmar que PASSA.
- [ ] **Step 5:** Commit `feat(backend): scaffold, fixtures e leitor de docx`.

---

### Task 2: Classificação por nome e separação demonstração × notas

**Files:**
- Create: `backend/app/ingest/classify.py`, `backend/app/ingest/split.py`, `backend/tests/test_classify_split.py`

**Interfaces:**
- Consumes: `read_docx`, `RawParagraph`, `RawTable`, `TABELAS_DEMO`
- Produces:
  - `classify_filename(name: str) -> TipoFonte | None`: tira o diretório e um prefixo opcional `^[0-9a-f]{6,}-` e casa, sem diferenciar maiúsculas, `^BP_`→BP, `^DVP_`→DVP, `^BO_`→BO, `^BF_`→BF e `^DFC_`→DFC. Só aceita `.docx`.
  - `class IngestError(Exception)`.
  - `split_source(tipo: TipoFonte, items: list) -> tuple[list[TableBlock], list[RawParagraph | RawTable]]`. As N primeiras tabelas (N = `TABELAS_DEMO[tipo]`) são as de demonstração. Os itens das notas começam depois da N-ésima tabela, pulando um parágrafo `^Fonte:` imediato e parágrafos vazios. Levanta `IngestError` se o arquivo tiver menos de N tabelas: `"BP: esperado 5 quadros de demonstração antes das notas, encontrados 4"`.

- [ ] **Step 1: Testes**

```python
@pytest.mark.parametrize("name,tipo", [
    ("BP_e_Notas_Explicativas_2026.docx", "BP"), ("a6c46f53-BP_e_Notas_Explicativas_2026.docx", "BP"),
    ("DVP_COMAER_2026_4.docx", "DVP"), ("BO_SUCONT_2_2026_com_tabelas.docx", "BO"),
    ("bf_e_nota_2026_09.docx", "BF"), ("DFC_e_Nota_2026_10.docx", "DFC"),
    ("Relatorio.docx", None), ("BP_e_Notas.pdf", None)])
def test_classify(name, tipo): assert classify_filename(name) == tipo

@pytest.mark.parametrize("tipo,first_note", [
    ("BP", "Nota Explicativa 1: Caixa e Equivalente de Caixa"),
    ("DVP", "16 — Nota explicativa da DVP"),
    ("BO", "17. Execução Orçamentária da Receita"),
    ("BF", "19. Resultado Financeiro do Exercício"),
    ("DFC", "Notas Explicativas às Demonstrações Contábeis – COMAER – Outubro de 2026 / Subcontabilidade – DIREF / SEFA")])
def test_split(fontes, tipo, first_note):
    demo, rest = split_source(tipo, read_docx(fontes[tipo]))
    assert len(demo) == TABELAS_DEMO[tipo]
    assert rest[0].text.startswith(first_note[:40])

def test_split_too_few_tables(fontes):
    items = [i for i in read_docx(fontes["BP"]) if not isinstance(i, RawTable)]
    with pytest.raises(IngestError, match="esperado 5"): split_source("BP", items)
```

- [ ] **Step 2:** Rodar e confirmar que falha. **Step 3:** Implementar. **Step 4:** Rodar e confirmar que passa. **Step 5:** Commit `feat(ingest): classificação e separação demonstração/notas`.

---

### Task 3: Parser das notas (títulos, legendas, tabelas, pendências, referências)

**Files:**
- Create: `backend/app/ingest/notes_parser.py`, `backend/tests/test_notes_parser.py`

**Interfaces:**
- Consumes: `RawParagraph`, `RawTable`, modelos.
- Produces: `parse_notes(tipo: TipoFonte, items: list) -> tuple[list[Block], list[Aviso]]`

**Regras, aplicadas em ordem a cada parágrafo `t = text.strip()`; `last_l1` é o último número de nível 1 **da própria origem**:**

1. Descartar se `t == ""` ou se casar `^Notas Explicativas às Demonstrações Contábeis\b`.
2. `^Nota Explicativa\s+(\d+)\s*:\s*(.+)$`: se `n == last_l1`, gera Heading nível 2 com o texto do grupo 2 e um aviso "título de nota repetido convertido em subtítulo". Caso contrário, Heading nível 1 com o grupo 2 e `last_l1 = n`.
3. `^(\d+)\s*[—–-]\s*(.+)$`: Heading nível 1 com o grupo 2. **Exceção definida pelo usuário** em `TITULO_OVERRIDE = {("DVP", "Nota explicativa da DVP"): "Resultado Patrimonial do Exercício"}`.
4. `^(\d+)\.(\d+)\.?\s+(.+)$`, com o 1º número igual a `last_l1` e `len(t) <= 120`: Heading nível 2 com o grupo 3.
5. `^(\d+)\.\s+(.+)$`, com `len(t) <= 120`, sem `.` no final, e (`last_l1 is None` ou `n == last_l1 + 1`): Heading nível 1 com o grupo 2. Fora disso é parágrafo; é assim que `1. Desvalorização…` da DVP continua como texto.
6. `^\*\*(.+?)\*\*\s*(\n(.*))?$` (DOTALL): Heading nível 2 com o grupo 1. Se houver grupo 3, vira um ParagraphBlock com o restante, mantendo os runs após remover o prefixo.
7. `^Tabela\s+(\d+|X+)\s*[:—–-]\s*(.+)$` (sem diferenciar maiúsculas): guardar como `pending_caption`, que se aplica à **próxima** tabela.
8. `^R\$ milhares$` ou `^Valores na unidade do arquivo de origem$`: descartar. A unidade é sempre `UNIDADE`.
9. `^Fonte:` imediatamente após uma tabela: vai para `table.fonte` (texto literal).
10. Qualquer outro caso: ParagraphBlock com os runs originais.

Uma tabela consome `pending_caption`. Uma tabela sem legenda gera aviso `alerta` "tabela sem título".

- **Pendências:** os padrões `\[Pendente[^\]]*\]`, `\[informar[^\]]*\]`, `\bX{3,}\b` e `Texto sujeito a ratificação pelo contador` preenchem `ParagraphBlock.pendencias` (com os trechos encontrados).
- **Referências cruzadas:** `\bNota(?:\s+Explicativa)?\s*(?:n[º°o.]*\s*)?\d+` e `\bTabela\s+\d+` dentro de parágrafos geram `Aviso(nivel="alerta", mensagem="Referência a número no texto: '…' — conferir com a nova numeração", block_id=...)`.

- [ ] **Step 1: Testes**

```python
def notes_of(fontes, tipo):
    _, rest = split_source(tipo, read_docx(fontes[tipo])); return parse_notes(tipo, rest)

def heads(blocks, lvl): return [b.text for b in blocks if b.kind == "heading" and b.level == lvl]
def tables(blocks): return [b for b in blocks if b.kind == "table"]

def test_bp(fontes):
    b, av = notes_of(fontes, "BP")
    assert len(heads(b, 1)) == 15 and heads(b, 1)[0] == "Caixa e Equivalente de Caixa"
    assert "Bens Móveis" in heads(b, 2)
    assert "Obrigações Contratuais – Por Contratado" in heads(b, 2)
    assert len(tables(b)) == 22
    assert tables(b)[0].caption == "Caixa e Equivalentes de Caixa – Composição"
    assert tables(b)[0].fonte == "Fonte: SIAFI."
    assert any("XXXX" in p for x in b if x.kind == "paragraph" for p in x.pendencias)

def test_dvp(fontes):
    b, av = notes_of(fontes, "DVP")
    assert heads(b, 1) == ["Resultado Patrimonial do Exercício"]
    assert len(tables(b)) == 2 and tables(b)[0].caption.startswith("Variações Patrimoniais Aumentativas")
    assert not any(x.kind == "paragraph" and "unidade do arquivo" in "".join(r.text for r in x.runs) for x in b)
    paras = [x for x in b if x.kind == "paragraph"]
    assert any(p.runs and "".join(r.text for r in p.runs).startswith("1. Desvalorização") for p in paras)
    assert any(x.pendencias for x in paras)

def test_bo(fontes):
    b, _ = notes_of(fontes, "BO")
    assert heads(b, 1) == ["Execução Orçamentária da Receita", "Execução Orçamentária da Despesa"]
    assert heads(b, 2) == ["Receitas Correntes", "Receitas de Capital", "Despesas Correntes", "Despesas de Capital"]
    assert len(tables(b)) == 8 and tables(b)[0].caption == "Receitas Realizadas – Composição"

def test_bf_dfc(fontes):
    bf, _ = notes_of(fontes, "BF"); dfc, _ = notes_of(fontes, "DFC")
    assert heads(bf, 1) == ["Resultado Financeiro do Exercício"] and len(tables(bf)) == 1
    assert heads(dfc, 1) == ["Geração Líquida de Caixa e Equivalente de Caixa"]
    assert len(heads(dfc, 2)) == 4 and len(tables(dfc)) == 1
    assert not any(x.kind == "paragraph" and "Outubro de 2026 /" in x.runs[0].text for x in dfc)

def test_cross_reference_warning():
    items = [RawParagraph(text="X. Conforme Nota n° 8 e Tabela 22.", runs=[Run(text="X. Conforme Nota n° 8 e Tabela 22.")])]
    _, av = parse_notes("BO", items)
    assert sum("Referência a número" in a.mensagem for a in av) == 2
```

- [ ] **Step 2:** Rodar e confirmar que falha. **Step 3:** Implementar. **Step 4:** Rodar e confirmar que passa. **Step 5:** Commit `feat(ingest): parser de notas`.

---

### Task 4: Detecção do trimestre

**Files:**
- Create: `backend/app/ingest/periodo.py`, `backend/tests/test_periodo.py`

**Interfaces:**
- Produces: `detect_periodo(fontes: dict[TipoFonte, Fonte]) -> tuple[Periodo | None, list[Aviso]]`
  - Cada fonte "vota" com a data mais recente `dd/mm/aaaa` encontrada no texto das células das suas tabelas de notas. Se não houver nenhuma, vale o padrão `_(\d{4})_(\d{1,2})` do nome do arquivo, mas só quando o 2º número estiver entre 3 e 12 (tratado como mês).
  - Mês → trimestre: `(mes - 1) // 3 + 1`.
  - Resultado: o voto da maioria. Para cada fonte que diverge, aviso `alerta` "DFC refere-se a 31/10/2026 (4º Trimestre de 2026); período adotado: 3º Trimestre de 2026".
- Produces: `rotulo(p: Periodo) -> str`, que retorna `f"{p.trimestre}º Trimestre de {p.ano}"`.

- [ ] **Step 1: Testes**
  - `detect_periodo(projeto_das_amostras.fontes)` retorna `Periodo(trimestre=3, ano=2026)` e exatamente 1 aviso, que contém `"DFC"` e `"31/10/2026"`.
  - Com só o BP, retorna `Periodo(3, 2026)` e nenhum aviso.
  - `rotulo(Periodo(trimestre=4, ano=2026)) == "4º Trimestre de 2026"`.
- [ ] **Step 2–5:** Falha → implementação → passa → commit `feat(ingest): detecção de trimestre`.

---

### Task 5: Montagem do projeto, renumeração e blocos estáticos

**Files:**
- Create: `backend/app/ingest/builder.py`, `backend/app/numbering.py`, `backend/app/ingest/template_static.py`, `backend/tests/test_builder.py`

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces (funções puras, sem disco):
  - `new_project() -> Project`: `id = uuid4().hex`. Preenche `dmpl_tabela` com a 14ª tabela da zona de demonstrações do modelo, com as células das colunas de índice ≥ 2 nas linhas que não são `header` esvaziadas (`text=""`), e `dmpl_notas` conforme o modelo de dados.
  - `ingest_source(filename: str, data: bytes) -> tuple[Fonte, list[Aviso]]`: classifica, lê, separa e analisa. Levanta `IngestError` com mensagem em português: nome desconhecido gera `"Arquivo '{nome}' não reconhecido: o nome deve começar com BP_, DVP_, BO_, BF_ ou DFC_"`; `.docx` inválido gera `"Arquivo '{nome}' não é um documento Word válido"`; quantidade de quadros errada usa a mensagem da Task 2.
  - `apply_source(project: Project, fonte: Fonte, avisos: list[Aviso]) -> Project`: substitui `project.fontes[fonte.tipo]`, remove os avisos antigos daquela origem e acrescenta os novos. Depois recalcula `periodo_detectado` (que pode gerar avisos de divergência) e, se `periodo` for `None`, adota o detectado. Termina com `renumber`.
  - `renumber(project: Project) -> Project`: percorre `ORDEM_FONTES` e depois `dmpl_notas`. Headings nível 1 recebem `"1"…"N"`; nível 2 recebem `"{n}.{m}"`, reiniciando `m` a cada nível 1. Tabelas das notas recebem `1…M`. As tabelas de demonstração e a da DMPL ficam com `numero=None`.
  - `static_preview_blocks() -> dict[str, list[Block]]`, com as chaves `capa`, `siglas`, `apresentacao` e `base_preparacao`. São blocos **somente leitura** do modelo, extraídos com `read_docx` entre âncoras de texto: capa vai até o parágrafo "É permitida a reprodução…"; siglas vai de "LISTA DE SIGLAS" a "APRESENTAÇÃO"; apresentação vai de "APRESENTAÇÃO" a "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS" (estilo Heading 1); base_preparacao vai de "Base de Preparação das Demonstrações e das Práticas Contábeis" até o "NOTAS EXPLICATIVAS" em Heading 1. O resultado fica em cache com `functools.cache`.

- [ ] **Step 1: Testes**
  - `project_completo` (conftest) é `new_project()` com `apply_source` das 5 amostras.
  - Total de headings nível 1 em todas as notas igual a **21**; títulos `16`, `17`, `19`, `20` e `21` iguais a `"Resultado Patrimonial do Exercício"`, `"Execução Orçamentária da Receita"`, `"Resultado Financeiro do Exercício"`, `"Geração Líquida de Caixa e Equivalente de Caixa"` e `"Demonstração das Mutações do Patrimônio Líquido"`.
  - Total de tabelas numeradas igual a **34**; a primeira da DVP tem `numero == 23`.
  - O heading nível 2 "Receitas Correntes" tem `numero == "17.1"`.
  - Todas as células de valor de `dmpl_tabela` (colunas ≥ 2, linhas `body`/`total`) estão vazias, e a linha de cabeçalho preserva `"Especificação"`.
  - Aplicar o BP duas vezes não duplica avisos nem notas.
  - `Project.model_validate_json(p.model_dump_json()) == p`, o que garante a ida e volta para o navegador.
  - `static_preview_blocks()["apresentacao"][0]` começa com "A Diretoria de Economia e Finanças da Aeronáutica".
- [ ] **Step 2–5:** Falha → implementação → passa → commit `feat: montagem do projeto e numeração`.

---

### Task 6: API HTTP sem estado e entrada da Vercel

**Files:**
- Create: `backend/app/api.py`, `backend/app/main.py`, `api/index.py`, `requirements.txt`, `vercel.json`, `backend/tests/test_api.py`

**Interfaces:**
- Consumes: `new_project`, `ingest_source`, `apply_source`, `renumber`, `static_preview_blocks`, `PALETAS` (Task 7) e `export_docx` (Task 8; até lá, `/exportar` pode retornar 501).
- Produces (prefixo `/api`, nenhuma rota grava em disco):
  - `POST /projetos` → `201 Project` (novo, vazio).
  - `POST /fontes` (multipart: campo `arquivo` com **um** `.docx` e campo `projeto` com o JSON do Project atual) → `{"projeto": Project, "erro": null}`. Em caso de `IngestError`, retorna `422 {"projeto": <inalterado>, "erro": "<mensagem>"}`. Arquivo com mais de 4 MB retorna `413 {"erro": "Arquivo acima de 4 MB"}`. O frontend envia um arquivo por vez e reaplica o projeto retornado.
  - `POST /renumerar` (body Project) → `Project` (validado e renumerado; o frontend chama ao salvar).
  - `POST /exportar` (body Project) → `.docx` com `Content-Type` `application/vnd.openxmlformats-officedocument.wordprocessingml.document` e `Content-Disposition: attachment; filename="Notas_Explicativas_COMAER_{t}T{aaaa}.docx"`. Retorna 409 `{"detail": "Faltam arquivos: DFC, …"}` se faltar fonte, e 409 se `periodo` for `None`.
  - `GET /paletas` → `[{"id": "azul", "nome": "Azul e Branco (padrão)", "cores": {...}}, ...]`
  - `GET /estatico` → `static_preview_blocks()`
  - `main.py` cria o `FastAPI()` com `include_router(api, prefix="/api")`. Só quando executado localmente (`if Path("frontend/dist").exists()`) também monta `frontend/dist` em `/` com `StaticFiles(html=True)`.
- `api/index.py`: `sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))`, depois `from app.main import app`.
- `requirements.txt` (raiz, lido pela Vercel): `fastapi`, `python-docx`, `lxml`, `pydantic>=2`, `python-multipart`, com versões fixadas iguais às do `backend/pyproject.toml`.
- `vercel.json`:

```json
{
  "buildCommand": "npm --prefix frontend ci && npm --prefix frontend run build",
  "outputDirectory": "frontend/dist",
  "functions": { "api/index.py": { "includeFiles": "backend/app/**", "maxDuration": 60, "memory": 1024 } },
  "rewrites": [{ "source": "/api/(.*)", "destination": "/api/index" }]
}
```

- [ ] **Step 1: Testes com `TestClient`**
  - `POST /projetos`, seguido de `POST /fontes` com cada amostra (encadeando o projeto devolvido), termina com `len(fontes) == 5`.
  - `POST /fontes` com `Relatorio.docx` retorna 422, `erro` contém "não reconhecido" e o `projeto` volta inalterado.
  - `POST /fontes` com bytes aleatórios e nome `BP_x.docx` retorna 422, e não 500.
  - Arquivo com 4,5 MB retorna 413.
  - `POST /exportar` sem a DFC retorna 409 com "DFC" no `detail`. Com as 5 fontes, retorna 200 e o corpo começa com `PK`.
  - Teste de contrato da Vercel: `importlib` de `api/index.py` expõe `app`, e `GET /api/paletas` via esse `app` retorna 3 itens.
- [ ] **Step 2–5:** Falha → implementação → passa → commit `feat(api): rotas sem estado e configuração Vercel`.

---

### Task 7: OOXML helpers, paletas e renderização de tabelas

**Files:**
- Create: `backend/app/export/ooxml.py`, `backend/app/export/themes.py`, `backend/app/export/tables.py`, `backend/tests/test_tables_paletas.py`

**Interfaces:**
- Produces (`ooxml.py`):
  - `make_runs(runs: list[Run], rpr_proto=None) -> list[Element]`: divide o texto por `\n` e insere `<w:br/>`. O escape de XML fica com o lxml; **nunca** montar XML por concatenação de strings com texto de usuário.
  - `make_paragraph(runs, ppr_proto=None) -> Element`
  - `add_bookmark(p, name: str, bid: int)`
  - `hyperlink_anchor(anchor: str, runs) -> Element`
  - `field_runs(instr: str, cached: str) -> list[Element]`: runs `begin` / `instrText` / `separate` / texto em cache / `end`.
  - `replace_text_across_runs(p_el, pattern: re.Pattern, repl: str) -> int`: junta o texto dos `w:t` do parágrafo, aplica a troca e devolve o resultado ao primeiro run atingido, esvaziando os demais runs envolvidos. Retorna o número de trocas.
- Produces (`themes.py`): `@dataclass(frozen=True) class Paleta: id; nome; demo_header_fill; demo_header_text; note_header_fill; note_header_text; total_fill: str | None; border_color; accent` e `PALETAS: dict[str, Paleta]`. As três paletas usam a **mesma estrutura** do modelo (bordas, negritos, recuos e linha de legenda); só as cores mudam.
  - `azul` ("Azul e Branco (padrão)"), com os valores do modelo: `demo_header_fill="285F98"`, `demo_header_text="FFFFFF"`, `note_header_fill="DEEAF6"`, `note_header_text="000000"`, `total_fill=None`, `border_color="2F5496"`, `accent="2F5496"`. As espessuras e posições das bordas reproduzem as `tblBorders`/`tcBorders` da tabela BP Ativo e da 1ª tabela das notas do modelo (ler do modelo ao implementar e fixar como constantes).
  - `verde` ("Verde e Branco"): `demo_header_fill="1E6B52"`, `demo_header_text="FFFFFF"`, `note_header_fill="DFF0E8"`, `note_header_text="000000"`, `total_fill=None`, `border_color="1E6B52"`, `accent="1E6B52"`.
  - `grafite` ("Grafite e Branco"): `demo_header_fill="3A3F47"`, `demo_header_text="FFFFFF"`, `note_header_fill="E6E8EB"`, `note_header_text="000000"`, `total_fill=None`, `border_color="3A3F47"`, `accent="3A3F47"`.
  - Ao exportar, as cores originais das tabelas de origem (`285F98`, `305496`, `DEEAF6`, `DAE9F8`, `DBE8F5`, etc.) são **descartadas** e substituídas pelas da paleta, conforme o papel da linha.
- Produces (`tables.py`):
  - `render_table(t: TableBlock, paleta: Paleta, *, width_twips: int, kind: Literal["demo", "nota"], tbl_pr_proto=None) -> Element`. As larguras são `t.widths` escaladas proporcionalmente para somar `width_twips`. Para `kind="nota"` com `t.numero`, a 1ª linha é a de legenda, como no modelo: uma célula com `gridSpan = ncols - 1` contendo o texto `"Tabela "`, o campo `SEQ Tabela \* ARABIC` com cache `str(numero)` e `" — {caption}"`, mais uma última célula alinhada à direita com `UNIDADE`. O bookmark `_TocTab{numero:03d}` envolve a legenda. O preenchimento segue o papel da linha; `bold` e `indent` vêm da célula de origem; números ficam alinhados à direita quando `align` de origem for `left`, e a 1ª coluna nunca.
  - `render_fonte(text: str, ppr_proto) -> Element`

- [ ] **Step 1: Testes**
  - `make_runs([Run(text="a & b <c>\nlinha2")])`, serializado, contém `a &amp; b &lt;c&gt;`, um `<w:br/>` e `linha2`. O documento resultante abre no `docx.Document`.
  - `replace_text_across_runs` num parágrafo com runs `["3", "º Trimes", "tre de 2026"]` e o padrão `[1-4]º Trimestre de \d{4}` → `"4º Trimestre de 2026"` deixa o texto do parágrafo igual a `"4º Trimestre de 2026"` e retorna 1.
  - `render_table` da 1ª tabela das notas do BP com a paleta `azul` tem 1ª linha com `"Tabela 1 — Caixa e Equivalentes de Caixa – Composição"` (texto concatenado) e um `instrText` contendo `SEQ Tabela`. A linha `header` tem `shd fill="DEEAF6"`.
  - Para cada paleta, o `fill` do cabeçalho de uma tabela `demo` é igual a `demo_header_fill`, e o XML da tabela renderizada não contém nenhuma cor de outra paleta nem as cores de origem `305496`/`DBE8F5` (exceto quando a paleta for `azul`, que usa `285F98`).
- [ ] **Step 2–5:** Falha → implementação → passa → commit `feat(export): helpers OOXML, paletas e tabelas`.

---

### Task 8: Montagem do `.docx` final

**Files:**
- Create: `backend/app/export/template.py`, `backend/app/export/toc.py`, `backend/app/export/exporter.py`, `backend/tests/test_exporter.py`
- Modify: `backend/app/api.py` (ligar `POST /exportar`)

**Interfaces:**
- Consumes: Tasks 5 e 7.
- Produces:
  - `export_docx(project: Project) -> bytes`
  - `template.locate(doc) -> Anchors`, com os elementos localizados **por texto e estilo, nunca por índice fixo**:
    - `toc_region` (do 1º `toc 1` após "SUMÁRIO" até o parágrafo com o `fldChar end` do campo TOC)
    - `lot_region` (do mesmo modo, após o Heading 1 "LISTA DE TABELAS")
    - `demo_tables` (as 14 tabelas entre o Heading 1 "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS" e o Heading 1 "Base de Preparação…"; `assert len == 14`)
    - `notes_heading` (o Heading 1 "NOTAS EXPLICATIVAS")
    - protótipos clonados **antes** de apagar a zona de notas: `pPr` do Heading 1 "Caixa e Equivalentes de Caixa", do Heading 2 "Moeda Nacional", do parágrafo de corpo seguinte e do parágrafo "Fonte: SIAFI."; `tblPr` da 1ª tabela das notas

**Algoritmo de `export_docx`:**
1. Abrir `assets/modelo.docx`, renumerar o projeto e obter `paleta = PALETAS[project.paleta]` e `rot = rotulo(project.periodo)`.
2. Trimestre: aplicar `replace_text_across_runs` com `[1-4]º Trimestre de \d{4}` → `rot` nos parágrafos da capa (antes da 1ª quebra de seção) e em todos os parágrafos de cada `section.header` e `section.footer`.
3. Demonstrações: mapear slots → tabelas com `SLOTS = {"BP": [0,1,2,3,4], "DVP": [5], "BO": [6,7,8,9], "BF": [10,11], "DFC": [12]}`. Cada tabela de origem substitui o slot correspondente em ordem, renderizada com `kind="demo"` e a largura da tabela do slot (`tblW`, ou a soma do `tblGrid`). **Slot excedente** (BF tem 1 tabela para 2 slots) é removido, junto com o parágrafo vazio entre as duas tabelas, se houver. Origem com mais tabelas que slots já foi barrada na Task 2. A DMPL (slot 13) é substituída por `render_table(project.dmpl_tabela, kind="demo")`.
4. Notas: remover todos os elementos do corpo depois de `notes_heading` até antes do `sectPr` final. Acrescentar, em ordem, os blocos de cada fonte e depois os de `dmpl_notas`:
   - Heading: parágrafo com o `pPr` protótipo do nível, bookmark `_TocNota{seq:03d}` e o texto **sem** o número (a numeração automática do estilo produz "1.", "1.1.").
   - Parágrafo: protótipo do corpo com `make_runs`.
   - Tabela: `render_table(kind="nota")`, seguida de `render_fonte(t.fonte)` quando houver.
5. Sumário (`toc.py`), com `build_toc(entries: list[TocEntry]) -> list[Element]` e `TocEntry(level: int, numero: str | None, text: str, anchor: str)`:
   - Entradas fixas: os títulos do modelo com o mesmo estilo `toc 1` e o bookmark `_Toc…` já existente no título (LISTA DE TABELAS, LISTA DE SIGLAS, APRESENTAÇÃO, DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS, os 8 títulos das demonstrações, Base de Preparação…, Resumo dos Principais Critérios…, NOTAS EXPLICATIVAS).
   - Entradas das notas: `"{numero}.\t{texto}"`, com `toc 1` ou `toc 2`.
   - Cada entrada é um `w:hyperlink w:anchor=…` com tabulação e campo `PAGEREF {anchor} \h` sem cache. A 1ª entrada abre o campo `TOC \o "1-2" \h \z \u`, a última fecha.
6. Lista de tabelas: `"Tabela {n} — {caption}"` com âncora `_TocTab{n:03d}`, no estilo `table of figures`, dentro do campo `TOC \h \z \c "Tabela"`. Se o parágrafo original final tinha quebra de página, acrescentar `<w:p><w:r><w:br w:type="page"/></w:r></w:p>`.
7. Em `word/settings.xml`, inserir `<w:updateFields w:val="true"/>` para o Word atualizar números de página e campos ao abrir. Isso é necessário porque o app não pagina o documento.
8. Salvar em `BytesIO` e retornar.

- [ ] **Step 1: Testes** (`out = docx.Document(BytesIO(export_docx(project_completo)))`)
  - O texto da capa contém `"3º Trimestre de 2026"`. Com `periodo=Periodo(4, 2026)`, a capa e todos os headers contêm `"4º Trimestre de 2026"` e nenhum contém `"3º Trimestre"`.
  - Há exatamente 13 tabelas entre "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS" e "Base de Preparação…" (14 − 1, pelo slot excedente do BF). A 1ª célula da 1ª é `"ATIVO"`; a da DMPL tem as células de valor vazias.
  - Depois de "NOTAS EXPLICATIVAS" há 21 parágrafos de estilo Heading 1 e 34 tabelas. A legenda da tabela 34 contém `"Geração Líquida de Caixa e Equivalentes de Caixa – Composição por Atividade"`.
  - O último Heading 1 é `"Demonstração das Mutações do Patrimônio Líquido"`.
  - Cada `w:hyperlink/@w:anchor` do sumário e da lista de tabelas tem um `w:bookmarkStart/@w:name` correspondente no documento (zero âncoras órfãs).
  - A lista de tabelas tem 34 entradas, e o sumário tem 21 entradas `toc 1` de notas mais as de nível 2 (17.1 etc.).
  - O texto de "APRESENTAÇÃO" e de "Base de Preparação…" é idêntico ao do modelo (comparar `"\n".join` dos parágrafos entre as âncoras).
  - `settings.xml` contém `updateFields`.
  - Limites da Vercel: `len(export_docx(project_completo)) < 4_000_000` e `len(project_completo.model_dump_json().encode()) < 4_000_000`.
  - Com `paleta="verde"`, nenhuma tabela do documento contém `285F98`, `305496` ou `DEEAF6`.
  - Validação: `soffice --headless --convert-to pdf` do arquivo gerado termina com código 0 (marcar `@pytest.mark.slow`; pular se não houver `soffice`).
- [ ] **Step 2–5:** Falha → implementação → passa → commit `feat(export): geração do docx consolidado`.

---

### Task 9: Frontend — scaffold, estado e aba "Arquivos"

**Files:**
- Create: `frontend/package.json`, `vite.config.ts` (proxy de `/api` para `http://localhost:8000`), `tsconfig.json`, `index.html`, `src/main.tsx`, `src/types.ts`, `src/api.ts`, `src/storage.ts`, `src/state.ts`, `src/App.tsx`, `src/tabs/ArquivosTab.tsx`, `tests/arquivos.test.tsx`

**Interfaces:**
- Consumes: as rotas da Task 6 e `types.ts`, que espelha `model.py` campo a campo.
- Produces:
  - `storage.ts`: `carregar(): Promise<Project | null>`, `gravar(p: Project): Promise<void>` e `disponivel(): Promise<boolean>`, usando `idb-keyval` com a chave `"consolidador.projeto"`. Toda chamada fica dentro de try/catch; se o IndexedDB falhar, cai para uma variável em memória e `disponivel()` retorna `false`.
  - `useProject()` → `{ projeto, salvo: Project | null, dirty, persistente: boolean, setProjeto(p), salvar(): Promise<void>, enviarArquivos(files: File[]): Promise<ErroArquivo[]>, baixar(): Promise<void>, novoProjeto(): Promise<void> }`.
    - Ao iniciar: `carregar()`; se não houver projeto, `POST /api/projetos`.
    - `salvar()`: `POST /api/renumerar` com o projeto em edição, depois `gravar(resultado)`; `salvo` passa a ser o resultado e `dirty` vira `false`.
    - `enviarArquivos`: envia **um arquivo por vez** a `POST /api/fontes`, encadeando o projeto devolvido. Erros de 422 e 413 são coletados por arquivo. No fim, `salvar()` é chamado automaticamente, já que a ingestão substitui conteúdo.
    - `baixar()`: `POST /api/exportar` com `salvo` (nunca com o estado em edição), depois `Blob` e `<a download>` usando o nome do `Content-Disposition`.
  - Botão **Novo projeto** (com confirmação): descarta o projeto salvo no navegador.
  - Se `persistente` for `false`, um banner mostra: "As alterações não serão mantidas ao fechar a página (armazenamento do navegador indisponível)".
  - `App`: cabeçalho "Consolidador de Notas Explicativas — COMAER", abas **Arquivos | Prévia e edição | Design** e barra com os botões **Salvar alterações** (habilitado se `dirty`) e **Baixar Word**. O download fica desabilitado se `dirty`, se faltar fonte ou se o projeto nunca tiver sido salvo, com `title` explicando o motivo.
  - `ArquivosTab`:
    - Zona de arrastar e soltar com `<input type=file multiple accept=".docx">`.
    - Lista com as 5 fontes esperadas (BP, DVP, BO, BF, DFC) e o status de cada uma: ✓ com o nome do arquivo, ou "pendente".
    - Erros por arquivo.
    - Seletor de trimestre (1º–4º) e ano, preenchido com `periodo`, que altera o projeto (dirty).
    - Lista de `avisos` agrupada por origem.
    - Reenviar uma fonte já carregada pede confirmação: "Substituir o BP descartará as edições feitas nas notas do BP. Continuar?"

- [ ] **Step 1: Testes (vitest + testing-library + `fake-indexeddb/auto`, com `fetch` mockado)**
  - Ao renderizar com um projeto sem fontes, aparecem 5 itens "pendente" e "Baixar Word" está desabilitado.
  - Depois de `salvar()`, um novo `render` do App (simulando recarregar a página) mostra o mesmo projeto, lido do IndexedDB.
  - Com `idb-keyval` mockado para rejeitar, o app renderiza e mostra o banner de armazenamento indisponível.
  - `baixar()` envia o projeto **salvo**: depois de editar sem salvar, o botão fica desabilitado.
  - Um upload que recebe 413 mostra "Arquivo acima de 4 MB" junto ao nome do arquivo.
  - Mudar o trimestre para 4 habilita "Salvar alterações".
  - Quando a resposta do upload traz um erro, a mensagem aparece junto ao nome do arquivo.
- [ ] **Step 2–5:** Falha (`npx vitest run`) → implementação → passa → commit `feat(frontend): scaffold e aba Arquivos`.

---

### Task 10: Aba "Prévia e edição"

**Files:**
- Create: `frontend/src/tabs/PreviaTab.tsx`, `src/preview/BlockView.tsx`, `src/preview/TableView.tsx`, `src/preview/Editable.tsx`, `src/styles/paletas.css`, `tests/previa.test.tsx`

**Interfaces:**
- Consumes: `useProject`, `GET /api/estatico`.
- Produces:
  - `Editable({value, onChange, multiline, readOnly})`: `contentEditable="plaintext-only"`, com fallback para `contentEditable` e um `onPaste` que insere apenas `text/plain`. `onBlur` chama `onChange(el.innerText)` somente se o valor mudou. Edição de parágrafo: o texto editado substitui os runs por `[{text, bold: <bold do 1º run>, italic: <italic do 1º run>}]` **só quando o texto mudou**, para que parágrafos não editados mantenham a formatação mista.
  - `PreviaTab`: rolagem única em "folha A4" (largura de 210 mm, com `max-width: 100%`), nesta ordem:
    1. Capa (somente leitura, com o rótulo de trimestre atual destacado)
    2. Sumário e Lista de Tabelas, gerados no cliente a partir de `numero` e com links `href="#bloco-{id}"`
    3. Siglas e Apresentação (somente leitura)
    4. Demonstrações, na ordem do modelo, com os títulos do modelo e as tabelas editáveis célula a célula; a DMPL fica editável e com as células vazias destacadas
    5. Base de preparação (somente leitura)
    6. Notas com numeração (`{numero}. texto`) e títulos, parágrafos, legendas e células editáveis
  - Painel lateral **Pendências e avisos**: lista os blocos com `pendencias` (destacados em amarelo na prévia) e os avisos com `block_id`. Clicar rola até o bloco.
  - A classe `paleta-{projeto.paleta}` no contêiner aplica as cores de `paletas.css`, com os mesmos valores hex da Task 7.

- [ ] **Step 1: Testes**
  - Ao renderizar o projeto de exemplo (JSON gerado pelo backend em `tests/fixtures/projeto.json`, criado por um script em `backend/tests/` executado uma vez e versionado), aparecem "21. Demonstração das Mutações do Patrimônio Líquido" e "Tabela 34 —".
  - Editar a célula `[1][2]` da tabela do BP e disparar `blur` deixa `dirty === true` e altera o valor no estado.
  - Colar HTML `<b>x</b>` num parágrafo insere o texto puro `x`.
  - Um parágrafo com pendência tem a classe `pendente`, e o painel lista esse item.
- [ ] **Step 2–5:** Falha → implementação → passa → commit `feat(frontend): prévia editável`.

---

### Task 11: Aba "Design" (paletas)

**Files:**
- Create: `frontend/src/tabs/DesignTab.tsx`, `tests/design.test.tsx`

**Interfaces:**
- Consumes: `GET /api/paletas` e `useProject`.
- Produces: três cartões, um por paleta (**Azul e Branco (padrão)**, **Verde e Branco** e **Grafite e Branco**), cada um com o nome, as amostras de cor e uma miniatura com as 4 primeiras linhas da tabela BP Ativo e da Tabela 1 das notas renderizadas por `TableView` com a classe da paleta. Clicar define `projeto.paleta` (dirty). O cartão `azul` traz o selo "Padrão" e vem selecionado em todo projeto novo.

- [ ] **Step 1: Testes:** renderiza 3 cartões; o `azul` vem selecionado por padrão; clicar em "Verde e Branco" altera `projeto.paleta` para `"verde"` e habilita "Salvar alterações".
- [ ] **Step 2–5:** Falha → implementação → passa → commit `feat(frontend): aba Design com 3 paletas`.

---

### Task 12: Integração local, deploy na Vercel, README e teste ponta a ponta

**Files:**
- Create: `README.md`, `frontend/e2e/smoke.spec.ts`, `frontend/playwright.config.ts`, `scripts/dev.sh`

**Interfaces:**
- `scripts/dev.sh` (execução local em um só processo): `npm --prefix frontend run build`, seguido de `uvicorn app.main:app --app-dir backend --port 8000`. O `main.py` serve o `frontend/dist`.
- `README.md`, em português:
  - pré-requisitos e instalação (`pip install -e backend[dev]`, `npm --prefix frontend ci`);
  - execução local e testes;
  - deploy na Vercel: importar o repositório no painel da Vercel ("Add New → Project"), sem precisar configurar nada além do `vercel.json`;
  - aviso de que os dados ficam só no navegador de quem usa;
  - padrão de nomes dos arquivos e regras de parsing (copiar a tabela "Achados" e as regras da Task 3);
  - observação de que o Word pede para "atualizar campos" ao abrir.

- [ ] **Step 1: Escrever o e2e (Playwright, `--trace off`)**
  1. Abrir `/`.
  2. Enviar os 5 arquivos de `backend/tests/fixtures/fontes`.
  3. Ver o alerta "DFC refere-se a 31/10/2026".
  4. Na aba Design, escolher "Verde e Branco".
  5. Ir à aba Prévia, editar o 1º parágrafo da nota 19 para `"Texto editado & <teste>"` e salvar.
  6. **Recarregar a página** e confirmar que o texto editado continua lá.
  7. Clicar em "Baixar Word" e salvar o download.
  8. Verificar, com `python3 -c` via `child_process`, que o docx contém `Texto editado & <teste>`, tem 21 Heading 1 após "NOTAS EXPLICATIVAS" e usa o preenchimento `1E6B52`.
- [ ] **Step 2:** Rodar `npx playwright test --trace off` com o servidor do `dev.sh` ativo e confirmar que PASSA.
- [ ] **Step 3:** Rodar a suíte completa (`pytest`, `npx vitest run` e o e2e) e confirmar que tudo está verde.
- [ ] **Step 4:** Simular o build da Vercel localmente: `npm --prefix frontend ci && npm --prefix frontend run build` termina com sucesso, e `python -c "import sys; sys.path.insert(0,'api'); import index; print(index.app)"` imprime o app. (O `vercel build` com a CLI é opcional, se estiver disponível.)
- [ ] **Step 5:** Commit `docs: README, e2e e configuração de deploy`.
- [ ] **Step 6: Publicação.** Publicar é uma ação externa, então **é preciso confirmar com o usuário antes**. O caminho preferido é o usuário importar o repositório público na Vercel pelo painel; a alternativa é criar o projeto ligado ao repositório Git pelo conector da Vercel, se ele autorizar. Depois do deploy, abrir a URL, enviar o BP pela interface e confirmar que a prévia carrega e que `POST /api/exportar` com as 5 amostras devolve o `.docx` (status 200, abaixo de 4,5 MB).

---

## Decisões do usuário (02/12/2026)

1. Nota 16: título "Resultado Patrimonial do Exercício".
2. Três paletas de cores (Azul e Branco como padrão, igual ao modelo; Verde e Branco; Grafite e Branco). Os tons das duas paletas extras são uma proposta e podem ser ajustados em `themes.py` e `paletas.css`.
3. Todas as demonstrações e tabelas em R$ milhares.
4. Execução local e publicação na Vercel. Por isso, o backend é sem estado e os projetos ficam no navegador.
5. O repositório é público, e os arquivos de exemplo podem ser versionados como fixtures.
