import { get, set } from "idb-keyval";
import type { Project } from "./types";

const CHAVE = "consolidador.projeto";
let memoria: Project | null = null;
let persistente = true;

export async function carregar(): Promise<Project | null> {
  try {
    const p = (await get(CHAVE)) as Project | undefined;
    return p ?? null;
  } catch {
    persistente = false;
    return memoria;
  }
}

export async function gravar(p: Project): Promise<boolean> {
  memoria = p;
  try {
    await set(CHAVE, p);
    return true;
  } catch {
    persistente = false;
    return false;
  }
}

export const armazenamentoPersistente = () => persistente;
