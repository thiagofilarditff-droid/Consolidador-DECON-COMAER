# Consolidador de Notas Explicativas — DECON/COMAER

Aplicativo que recebe os arquivos Word das demonstrações diagramadas (BP, DVP, BO, BF e DFC), monta as
Notas Explicativas do COMAER sobre o *arquivo modelo para criação das notas*, mostra uma **prévia editável**
e, depois de **salvar**, entrega **um único arquivo Word** para download.

Plano de implementação: `docs/superpowers/plans/2026-12-02-consolidador-notas-explicativas.md`.

## Como usar

1. **Arquivos:** envie os cinco `.docx` (um por demonstração). O app reconhece cada um pelo início do nome:

   | Prefixo do nome | Demonstração(ões) diagramada(s) | Texto das notas que entra no documento |
   |---|---|---|
   | `BP_…` | Balanço Patrimonial, Quadro de Ativos e Passivos Financeiros e Permanente, Quadro de Compensações, Demonstrativo do Superávit/Déficit | tudo que vem depois do Demonstrativo do Superávit/Déficit |
   | `DVP_…` | Demonstração das Variações Patrimoniais | texto após a DVP (nota "Resultado Patrimonial do Exercício") |
   | `BO_…` | Balanço Orçamentário, Despesas Orçamentárias, Restos a Pagar | texto após as 4 demonstrações (notas de receita e despesa) |
   | `BF_…` | Balanço Financeiro | texto após o BF |
   | `DFC_…` | Demonstração dos Fluxos de Caixa | texto após a DFC |

   A DMPL é repetida em branco para o contador preencher, e a nota da DMPL entra apenas com o título.
2. **Prévia e edição:** confira o documento e edite diretamente os textos, títulos e células. Trechos como
   `[Pendente: …]`, `XXXX` e "Texto sujeito a ratificação pelo contador" ficam destacados no painel lateral.
3. **Design:** escolha entre três paletas de cores (Azul e Branco — padrão, Verde e Branco, Grafite e Branco).
4. Clique em **Salvar alterações** e depois em **Baixar Word**. O download só é liberado com os 5 arquivos
   carregados e sem alterações pendentes.

### Regras de montagem

- Capa e página 2 mudam só o trimestre (e o cabeçalho de todas as páginas). Lista de siglas, Apresentação e
  "Base de Preparação…" não mudam.
- Sumário e Lista de Tabelas são gerados com hiperlinks. **O Word pergunta se deve atualizar os campos ao
  abrir o arquivo — responda "Sim"** para preencher os números de página. Se vierem em branco, clique no
  Sumário, aperte F9 e escolha "Atualizar o índice inteiro" (o app não consegue calcular a paginação do Word).
- Na coluna NE das demonstrações, cada número é um link para o título da nota; o número vem da numeração das
  notas do documento (os números dos arquivos de origem são ignorados).
- Quebras de linha manuais dentro de um parágrafo viram parágrafos separados, para a justificação do Word não
  esticar as palavras da linha anterior.
- As notas e as tabelas são **renumeradas** pelo app (1 a N); o texto de origem não é alterado. Referências
  como "Nota n° 8" ou "Tabela 22" dentro do texto geram um aviso para conferência manual.
- Todas as tabelas são apresentadas em R$ milhares.
- Se as origens são de períodos diferentes (ex.: DFC de 31/10 e demais de 30/09), o app adota o período da
  maioria, avisa e permite escolher outro na aba Arquivos.

## Arquitetura

- `backend/` — Python (FastAPI, python-docx). **Sem estado**: lê um `.docx` e devolve blocos em JSON; recebe o
  projeto e devolve o `.docx` final. Nada é gravado no servidor.
- `frontend/` — React + Vite. O projeto e as edições ficam **no navegador** (IndexedDB) de quem usa; cada
  pessoa vê apenas o próprio trabalho.
- `api/index.py`, `vercel.json`, `requirements.txt` — publicação na Vercel (site estático + função Python).
  Limite da Vercel: 4,5 MB por requisição; por isso o envio é um arquivo por vez (máx. 4 MB).

## Desenvolvimento

```bash
pip install -e "backend[dev]"
npm --prefix frontend ci
```

```bash
scripts/dev.sh            # compila o frontend e serve tudo em http://localhost:8000
```

```bash
cd backend && python3 -m pytest -q          # testes do backend (adicione -m slow para o teste com LibreOffice)
```

```bash
cd frontend && npx vitest run               # testes do frontend
```

```bash
cd frontend && npm run build && (cd .. && scripts/dev.sh &) ; node e2e/smoke.cjs   # teste ponta a ponta (Playwright)
```

## Publicação na Vercel

Importe este repositório no painel da Vercel (**Add New → Project**). Não é preciso configurar nada além do
`vercel.json` incluído. Depois do primeiro deploy, abra a URL, envie um arquivo e confirme que a prévia
carrega e que **Baixar Word** gera o documento.
