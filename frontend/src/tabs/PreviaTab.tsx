import { useEffect, useMemo, useState } from "react";
import { obterEstatico } from "../api";
import { atualizarBloco } from "../blocks";
import { rotuloPeriodo } from "../periodo";
import BlockView from "../preview/BlockView";
import Navegacao, { type ItemNav } from "../preview/Navegacao";
import TableView from "../preview/TableView";
import { ORDEM_FONTES, type Block, type Estatico, type Project, type TableBlock, type TipoFonte } from "../types";

const TITULOS_DEMO: Record<TipoFonte, (string | null)[]> = {
  BP: ["Balanço Patrimonial", null, "Quadro de Ativos e Passivos Financeiros e Permanente", "Quadro de Compensações",
    "Demonstrativo do Superávit / Déficit Financeiro Apurado no Balanço Patrimonial"],
  DVP: ["Demonstração das Variações Patrimoniais"],
  BO: ["Balanço Orçamentário", null, "Execução dos Restos a Pagar não Processados",
    "Execução dos Restos a Pagar Processados e não Processados Liquidados"],
  BF: ["Balanço Financeiro"],
  DFC: ["Demonstração dos Fluxos de Caixa"],
};

const ir = (id: string) => document.getElementById(`bloco-${id}`)?.scrollIntoView?.({ behavior: "smooth", block: "center" });

interface Props { projeto: Project; setProjeto: (p: Project) => void }

export default function PreviaTab({ projeto, setProjeto }: Props) {
  const [est, setEst] = useState<Estatico | null>(null);
  useEffect(() => { void obterEstatico().then(setEst); }, []);

  const notas: Block[] = useMemo(
    () => [...ORDEM_FONTES.flatMap((t) => projeto.fontes[t]?.notas ?? []), ...projeto.dmpl_notas], [projeto]);
  const tabelas = notas.filter((b): b is TableBlock => b.kind === "table");
  const rotulo = projeto.periodo ? rotuloPeriodo(projeto.periodo) : "";

  const editar = (b: Block) => setProjeto(atualizarBloco(projeto, b.id, () => b));
  const editarTabela = (t: TableBlock) => setProjeto(atualizarBloco(projeto, t.id, () => t));
  const estaticos = (blocos: Block[]) => blocos.map((b) => <BlockView key={b.id} bloco={b} readOnly />);

  const itensNav: ItemNav[] = [
    { id: "sec-capa", rotulo: "Capa", nivel: 0 },
    { id: "sec-sumario", rotulo: "Sumário", nivel: 0 },
    { id: "sec-siglas", rotulo: "Lista de siglas", nivel: 0 },
    { id: "sec-apresentacao", rotulo: "Apresentação", nivel: 0 },
    { id: "sec-demonstracoes", rotulo: "Demonstrações contábeis", nivel: 0 },
    ...ORDEM_FONTES.flatMap((t) => (projeto.fontes[t]?.demo_tables ?? []).flatMap((tb, i) => {
      const titulo = TITULOS_DEMO[t][i];
      return titulo ? [{ id: `bloco-${tb.id}`, rotulo: titulo, nivel: 1 as const }] : [];
    })),
    { id: `bloco-${projeto.dmpl_tabela.id}`, rotulo: "Demonstração das Mutações do Patrimônio Líquido", nivel: 1 },
    { id: "sec-base", rotulo: "Base de preparação", nivel: 0 },
    { id: "sec-notas", rotulo: "Notas explicativas", nivel: 0 },
    ...notas.flatMap((b) => (b.kind === "heading"
      ? [{ id: `bloco-${b.id}`, rotulo: `${b.numero ?? ""}. ${b.text}`, nivel: b.level } as ItemNav] : [])),
  ];

  let notaAtual = "";
  const pendencias = notas.flatMap((b) => {
    if (b.kind === "heading") notaAtual = b.numero ?? "";
    if (b.kind !== "paragraph" || !b.pendencias.length) return [];
    const texto = b.pendencias[0].replace(/^\[|\]$/g, "").replace(/^Pendente:\s*/i, "");
    return [{ id: b.id, nota: notaAtual, texto: texto.length > 110 ? `${texto.slice(0, 107)}…` : texto }];
  });
  const avisosBloco = projeto.avisos.filter((a) => a.block_id);

  if (!est) return <p role="status">Carregando prévia…</p>;
  return (
    <div className="previa">
      <Navegacao itens={itensNav} />
      <div className="mesa">
      <div className={`folha paleta-${projeto.paleta}`} data-testid="folha">
        <section id="sec-capa" data-testid="capa" className="capa">
          {est.capa.map((b) => b.kind === "paragraph"
            ? <p key={b.id}>{b.runs.map((r) => r.text).join("").replace(/[1-4]º Trimestre de \d{4}/, rotulo)}</p>
            : null)}
        </section>

        <section id="sec-sumario" className="sumario">
          <h2>SUMÁRIO</h2>
          <ul>
            {["LISTA DE TABELAS", "LISTA DE SIGLAS", "APRESENTAÇÃO", "DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS",
              "Base de Preparação das Demonstrações e das Práticas Contábeis", "NOTAS EXPLICATIVAS"].map((t) => <li key={t}>{t}</li>)}
            {notas.filter((b) => b.kind === "heading").map((b) => b.kind === "heading" && (
              <li key={b.id} className={`n${b.level}`}><a href={`#bloco-${b.id}`}>{b.numero}. {b.text}</a></li>))}
          </ul>
          <h2>LISTA DE TABELAS</h2>
          <ul>
            {tabelas.map((t) => <li key={t.id}><a href={`#bloco-${t.id}`}>Tabela {t.numero} — {t.caption}</a></li>)}
          </ul>
        </section>

        <section id="sec-siglas"><h2>LISTA DE SIGLAS</h2>{estaticos(est.siglas)}</section>
        <section id="sec-apresentacao"><h2>APRESENTAÇÃO</h2>{estaticos(est.apresentacao)}</section>

        <section id="sec-demonstracoes" className="demonstracoes">
          <h2>DEMONSTRAÇÕES CONTÁBEIS CONSOLIDADAS</h2>
          {ORDEM_FONTES.map((t) => projeto.fontes[t]?.demo_tables.map((tb, i) => (
            <div key={tb.id} id={`bloco-${tb.id}`} className="demo">
              {TITULOS_DEMO[t][i] && <h3>{TITULOS_DEMO[t][i]}</h3>}
              <p className="unidade">R$ milhares</p>
              <TableView table={tb} kind="demo" onChange={editarTabela} />
            </div>
          )))}
          <div className="demo dmpl" id={`bloco-${projeto.dmpl_tabela.id}`}>
            <h3>Demonstração das Mutações do Patrimônio Líquido</h3>
            <p className="unidade">R$ milhares</p>
            <TableView table={projeto.dmpl_tabela} kind="demo" onChange={editarTabela} />
          </div>
        </section>

        <section id="sec-base"><h2>Base de Preparação das Demonstrações e das Práticas Contábeis</h2>{estaticos(est.base_preparacao)}</section>

        <section id="sec-notas" className="notas">
          <h2>NOTAS EXPLICATIVAS</h2>
          {notas.map((b) => <BlockView key={b.id} bloco={b} onChange={editar} />)}
        </section>
      </div>
      </div>

      <aside aria-label="Pendências e avisos" className="painel">
        <h4>Pendências e avisos</h4>
        <ul>
          {pendencias.map((p) => (
            <li key={p.id} className="pend">
              <i aria-hidden="true" />
              <button onClick={() => ir(p.id)}><b>{p.nota ? `Nota ${p.nota}` : "Texto"}</b><span>{p.texto}</span></button>
            </li>
          ))}
          {avisosBloco.map((a, i) => (
            <li key={`a${i}`} className={`pend aviso ${a.nivel}`}>
              <i aria-hidden="true" />
              <button onClick={() => a.block_id && ir(a.block_id)}><b>{a.origem}</b><span>{a.mensagem}</span></button>
            </li>
          ))}
        </ul>
        <p className="rodape">{pendencias.length} pendências abertas e {avisosBloco.length} avisos.</p>
      </aside>
    </div>
  );
}
