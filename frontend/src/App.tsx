import { useState } from "react";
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

  return (
    <div className="app">
      <header>
        <h1>Consolidador de Notas Explicativas — COMAER</h1>
        <div className="barra">
          <button onClick={() => void s.salvar()} disabled={!s.dirty}>Salvar alterações</button>
          <button disabled={!!motivo} title={motivo || "Gerar e baixar o documento Word"}
            onClick={() => s.baixar().then(() => setMsg(null), (e: Error) => setMsg(e.message))}>Baixar Word</button>
          <button onClick={() => { if (window.confirm("Descartar o projeto salvo neste navegador?")) void s.novoProjeto(); }}>Novo projeto</button>
          {s.dirty && <span className="sujo">Alterações não salvas</span>}
        </div>
        <p className="dica">Ao abrir o Word, clique em “Sim” para atualizar os campos. Se o Sumário ou a Lista de Tabelas vierem sem
          número de página, clique neles, aperte F9 e escolha “Atualizar o índice inteiro”.</p>
        {!s.persistente && <p className="banner">As alterações não serão mantidas ao fechar a página (armazenamento do navegador indisponível).</p>}
        {(msg || s.erro) && <p role="alert" className="banner erro">{msg ?? s.erro}</p>}
      </header>
      <nav role="tablist">
        <button role="tab" aria-selected={aba === "arquivos"} onClick={() => setAba("arquivos")}>Arquivos</button>
        <button role="tab" aria-selected={aba === "previa"} onClick={() => setAba("previa")}>Prévia e edição</button>
        <button role="tab" aria-selected={aba === "design"} onClick={() => setAba("design")}>Design</button>
      </nav>
      <main>
        {aba === "design" && <DesignTab projeto={s.projeto} setProjeto={s.setProjeto} />}
        {aba === "previa" && <PreviaTab projeto={s.projeto} setProjeto={s.setProjeto} />}
        {aba === "arquivos" && <ArquivosTab projeto={s.projeto} setProjeto={s.setProjeto} enviarArquivos={s.enviarArquivos} />}
      </main>
    </div>
  );
}
