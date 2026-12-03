import { useEffect, useMemo, useState } from "react";

export interface ItemNav { id: string; rotulo: string; nivel: 0 | 1 | 2 }

const normalizar = (t: string) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** Painel de navegação por título (como o do Word): clique leva ao título; a busca filtra a lista. */
export default function Navegacao({ itens }: { itens: ItemNav[] }) {
  const [busca, setBusca] = useState("");
  const [ativo, setAtivo] = useState<string | null>(null);

  const visiveis = useMemo(() => {
    const q = normalizar(busca.trim());
    return q ? itens.filter((i) => normalizar(i.rotulo).includes(q)) : itens;
  }, [itens, busca]);

  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") return;
    const dentro = new Set<string>();
    const obs = new IntersectionObserver((entradas) => {
      for (const e of entradas) (e.isIntersecting ? dentro.add(e.target.id) : dentro.delete(e.target.id));
      // entre os títulos na faixa de leitura, vale o mais adiante na lista (os mais internos vêm depois)
      const atual = [...itens].reverse().find((i) => dentro.has(i.id));
      if (atual) setAtivo(atual.id);
    }, { rootMargin: "0px 0px -75% 0px" });
    itens.forEach((i) => { const el = document.getElementById(i.id); if (el) obs.observe(el); });
    return () => obs.disconnect();
  }, [itens]);

  return (
    <nav aria-label="Navegação por título" className="navegacao">
      <h3>Navegação</h3>
      <input type="search" aria-label="Buscar título" placeholder="Buscar título…" value={busca}
        onChange={(e) => setBusca(e.target.value)} />
      <ul>
        {visiveis.map((i) => (
          <li key={i.id} className={`nv${i.nivel}${ativo === i.id ? " ativo" : ""}`}>
            <a href={`#${i.id}`} onClick={() => setAtivo(i.id)}>{i.rotulo}</a>
          </li>
        ))}
        {!visiveis.length && <li className="vazio">Nenhum título encontrado</li>}
      </ul>
    </nav>
  );
}
