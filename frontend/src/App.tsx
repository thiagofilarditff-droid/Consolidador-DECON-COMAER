import { useState } from "react";
import { rotuloPeriodo } from "./periodo";
import { faltantes, useProject } from "./state";
import ArquivosTab from "./tabs/ArquivosTab";
import DesignTab from "./tabs/DesignTab";
import PreviaTab from "./tabs/PreviaTab";
import "./styles/app.css";
import "./styles/paletas.css";
import "./styles/previa.css";

type Aba = "arquivos" | "previa" | "design";

export default function App() {
  const s = useProject();
  const [aba, setAba] = useState<Aba>("arquivos");
  const [msg, setMsg] = useState<string | null>(null);
  if (!s.projeto) return <p role="status">{s.erro ?? "Carregando…"}</p>;

  const falta = faltantes(s.projeto);
  const motivo = s.dirty ? "Salve as alterações antes de baixar"
    : falta.length ? `Faltam arquivos: ${falta.join(", ")}`
    : !s.salvo ? "Salve o projeto antes de baixar" : "";
  const periodo = s.projeto.periodo ? `, ${rotuloPeriodo(s.projeto.periodo)}` : "";

  return (
    <div className="app">
      <header className="topo">
        <img className="selo" src="/selo-sucont2.png" alt="Brasão da SUCONT-2" width={46} height={46} />
        <div className="nome">Notas explicativas<small>SUCONT-2{periodo}</small></div>
        <nav role="tablist" className="passos">
          <button role="tab" className="passo" aria-selected={aba === "arquivos"} data-feito={falta.length === 0}
            onClick={() => setAba("arquivos")}><b aria-hidden="true">{falta.length === 0 ? "✓" : "1"}</b>Arquivos</button>
          <span className="sep" aria-hidden="true" />
          <button role="tab" className="passo" aria-selected={aba === "previa"}
            onClick={() => setAba("previa")}><b aria-hidden="true">2</b>Prévia e edição</button>
          <span className="sep" aria-hidden="true" />
          <button role="tab" className="passo" aria-selected={aba === "design"}
            onClick={() => setAba("design")}>Design</button>
        </nav>
        <div className="acoes">
          {s.dirty && <span className="sujo">Alterações não salvas</span>}
          <button className="quieto" onClick={() => { if (window.confirm("Descartar o projeto salvo neste navegador?")) void s.novoProjeto(); }}>Novo projeto</button>
          <button className="sec" onClick={() => void s.salvar()} disabled={!s.dirty}>Salvar alterações</button>
          <button className="prim" disabled={!!motivo} title={motivo || "Gerar e baixar o documento Word"}
            onClick={() => s.baixar().then(() => setMsg(null), (e: Error) => setMsg(e.message))}>Baixar Word</button>
        </div>
      </header>
      {!s.persistente && <p className="banner">As alterações não serão mantidas ao fechar a página (armazenamento do navegador indisponível).</p>}
      {(msg || s.erro) && <p role="alert" className="banner erro">{msg ?? s.erro}</p>}
      <main className={`conteudo${aba === "previa" ? " cheio" : ""}`}>
        {aba === "design" && <DesignTab projeto={s.projeto} setProjeto={s.setProjeto} />}
        {aba === "previa" && <PreviaTab projeto={s.projeto} setProjeto={s.setProjeto} />}
        {aba === "arquivos" && <ArquivosTab projeto={s.projeto} setProjeto={s.setProjeto} enviarArquivos={s.enviarArquivos} />}
      </main>
    </div>
  );
}
