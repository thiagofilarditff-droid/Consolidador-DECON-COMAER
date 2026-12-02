import type { Block, Project, TableBlock } from "./types";

type Alvo = Block | TableBlock;

/** Substitui o bloco de `id` (em qualquer lista do projeto) pelo resultado de `fn`. */
export function atualizarBloco(p: Project, id: string, fn: (b: Alvo) => Alvo): Project {
  const troca = <T extends Alvo>(lista: T[]): T[] => lista.map((b) => (b.id === id ? (fn(b) as T) : b));
  const fontes = Object.fromEntries(
    Object.entries(p.fontes).map(([k, f]) => [k, f && { ...f, demo_tables: troca(f.demo_tables), notas: troca(f.notas) }]),
  ) as Project["fontes"];
  return {
    ...p,
    fontes,
    dmpl_tabela: p.dmpl_tabela.id === id ? (fn(p.dmpl_tabela) as TableBlock) : p.dmpl_tabela,
    dmpl_notas: troca(p.dmpl_notas),
  };
}

export const textoDoParagrafo = (runs: { text: string }[]) => runs.map((r) => r.text).join("");
