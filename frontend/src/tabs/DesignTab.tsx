import { useEffect, useState } from "react";
import { listarPaletas } from "../api";
import TableView from "../preview/TableView";
import type { PaletaInfo, Project, TableBlock } from "../types";

interface Props { projeto: Project; setProjeto: (p: Project) => void }

const amostra = (t: TableBlock | undefined, linhas: number): TableBlock | undefined =>
  t && { ...t, rows: t.rows.slice(0, linhas) };

export default function DesignTab({ projeto, setProjeto }: Props) {
  const [paletas, setPaletas] = useState<PaletaInfo[]>([]);
  useEffect(() => { void listarPaletas().then(setPaletas); }, []);

  const demo = amostra(projeto.fontes.BP?.demo_tables[0] ?? projeto.dmpl_tabela, 4);
  const nota = amostra(projeto.fontes.BP?.notas.find((b): b is TableBlock => b.kind === "table"), 4);

  return (
    <section className="aba-design pagina">
      <p>Escolha a paleta de cores aplicada a todas as demonstrações e tabelas do documento.</p>
      <div role="radiogroup" aria-label="Paleta de cores" className="cartoes">
        {paletas.map((p) => (
          <div key={p.id} className={`cartao paleta-${p.id}${projeto.paleta === p.id ? " ativo" : ""}`}>
            <label>
              <input type="radio" name="paleta" value={p.id} checked={projeto.paleta === p.id}
                onChange={() => setProjeto({ ...projeto, paleta: p.id })} />
              <strong>{p.nome}</strong>
              {p.id === "azul" && <span className="selo-padrao">Padrão</span>}
            </label>
            <div className="amostras">
              {["demo_header_fill", "escuro", "tinta"].map((k) => (
                <span key={k} className="cor" title={k} style={{ background: `#${p.cores[k]}` }} />
              ))}
            </div>
            <div className="miniatura">
              {demo && <TableView table={demo} kind="demo" />}
              <h3 className="nota-h1">6. Intangível</h3>
              {nota && <TableView table={nota} kind="nota" />}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
