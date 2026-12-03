import { useState } from "react";
import { rotuloPeriodo } from "../periodo";
import { ORDEM_FONTES, type ErroArquivo, type Project } from "../types";

interface Props {
  projeto: Project;
  setProjeto: (p: Project) => void;
  enviarArquivos: (f: File[]) => Promise<ErroArquivo[]>;
}

export default function ArquivosTab({ projeto, setProjeto, enviarArquivos }: Props) {
  const [erros, setErros] = useState<ErroArquivo[]>([]);
  const [ocupado, setOcupado] = useState(false);

  async function receber(lista: FileList | null) {
    if (!lista || !lista.length) return;
    const arquivos = Array.from(lista);
    const jaTem = arquivos.filter((a) => /^(?:[0-9a-f]{6,}-)?(BP|DVP|BO|BF|DFC)_/i.test(a.name)
      && projeto.fontes[a.name.replace(/^[0-9a-f]{6,}-/i, "").split("_")[0].toUpperCase() as keyof typeof projeto.fontes]);
    if (jaTem.length && !window.confirm(
      `Substituir ${jaTem.map((a) => a.name).join(", ")} descartará as edições feitas nas notas dessa fonte. Continuar?`)) return;
    setOcupado(true);
    setErros(await enviarArquivos(arquivos));
    setOcupado(false);
  }

  const p = projeto.periodo;
  const porOrigem = projeto.avisos.reduce<Record<string, typeof projeto.avisos>>((acc, a) => {
    (acc[a.origem] ??= []).push(a);
    return acc;
  }, {});

  return (
    <section className="aba-arquivos pagina">
      <label className="dropzone">
        <span>Arraste os arquivos Word (.docx) aqui ou clique para selecionar</span>
        <input data-testid="input-arquivos" type="file" multiple accept=".docx"
          onChange={(e) => { void receber(e.target.files); e.target.value = ""; }} />
      </label>
      {ocupado && <p role="status">Processando…</p>}

      <ul className="lista-fontes">
        {ORDEM_FONTES.map((t) => {
          const f = projeto.fontes[t];
          return (
            <li key={t} data-testid={`fonte-${t}`} className={f ? "ok" : "pendente"}>
              <strong>{t}</strong> {f ? <>✓ {f.arquivo}</> : <em>pendente</em>}
            </li>
          );
        })}
      </ul>

      {erros.length > 0 && (
        <ul className="erros" role="alert">
          {erros.map((e, i) => <li key={i}><strong>{e.arquivo}</strong>: {e.mensagem}</li>)}
        </ul>
      )}

      <fieldset className="periodo">
        <legend>Período</legend>
        <label>Trimestre{" "}
          <select aria-label="Trimestre" value={String(p?.trimestre ?? 3)}
            onChange={(e) => setProjeto({ ...projeto, periodo_manual: true, periodo: { trimestre: Number(e.target.value), ano: p?.ano ?? new Date().getFullYear() } })}>
            {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{n}º</option>)}
          </select>
        </label>{" "}
        <label>Ano{" "}
          <input aria-label="Ano" type="number" min={2000} max={2100} value={p?.ano ?? new Date().getFullYear()}
            onChange={(e) => setProjeto({ ...projeto, periodo_manual: true, periodo: { trimestre: p?.trimestre ?? 3, ano: Number(e.target.value) } })} />
        </label>
        {projeto.periodo_detectado && <small> Detectado: {rotuloPeriodo(projeto.periodo_detectado)}</small>}
      </fieldset>

      <section className="antes">
        <h3>Antes de baixar</h3>
        <p className="dica">Salve as alterações da prévia. Ao abrir o Word, clique em “Sim” para atualizar os campos. Se o Sumário ou a Lista
          de Tabelas vierem sem número de página, clique neles, aperte F9 e escolha “Atualizar o índice inteiro”.</p>
      </section>

      {Object.keys(porOrigem).length > 0 && (
        <details open className="avisos">
          <summary>Avisos ({projeto.avisos.length})</summary>
          {Object.entries(porOrigem).map(([origem, lista]) => (
            <div key={origem}>
              <h4>{origem}</h4>
              <ul>{lista.map((a, i) => <li key={i} className={a.nivel}>{a.mensagem}</li>)}</ul>
            </div>
          ))}
        </details>
      )}
    </section>
  );
}
