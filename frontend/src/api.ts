import type { Estatico, PaletaInfo, Project } from "./types";

async function lerJson(r: Response) {
  try { return await r.json(); } catch { return null; }
}

export async function criarProjeto(): Promise<Project> {
  const r = await fetch("/api/projetos", { method: "POST" });
  if (!r.ok) throw new Error("Não foi possível criar o projeto");
  return r.json();
}

export interface ResultadoFonte { projeto: Project | null; erro: string | null }

export async function enviarFonte(projeto: Project, arquivo: File): Promise<ResultadoFonte> {
  const fd = new FormData();
  fd.append("arquivo", arquivo, arquivo.name);
  fd.append("projeto", JSON.stringify(projeto));
  let r: Response;
  try {
    r = await fetch("/api/fontes", { method: "POST", body: fd });
  } catch {
    return { projeto: null, erro: "Falha de rede ao enviar o arquivo" };
  }
  if (r.status === 413) return { projeto: null, erro: "Arquivo acima de 4 MB" };
  const corpo = await lerJson(r);
  if (r.ok && corpo?.projeto) return { projeto: corpo.projeto, erro: null };
  return { projeto: null, erro: corpo?.erro ?? corpo?.detail ?? `Erro ${r.status} ao processar o arquivo` };
}

export async function renumerar(projeto: Project): Promise<Project> {
  const r = await fetch("/api/renumerar", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(projeto),
  });
  if (!r.ok) throw new Error("Não foi possível salvar o projeto");
  return r.json();
}

export async function exportar(projeto: Project): Promise<{ blob: Blob; nome: string }> {
  const r = await fetch("/api/exportar", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(projeto),
  });
  if (!r.ok) {
    const corpo = await lerJson(r);
    throw new Error(corpo?.detail ?? `Erro ${r.status} ao gerar o Word`);
  }
  const m = /filename="([^"]+)"/.exec(r.headers.get("Content-Disposition") ?? "");
  return { blob: await r.blob(), nome: m?.[1] ?? "Notas_Explicativas_COMAER.docx" };
}

export async function listarPaletas(): Promise<PaletaInfo[]> {
  return (await fetch("/api/paletas")).json();
}

export async function obterEstatico(): Promise<Estatico> {
  return (await fetch("/api/estatico")).json();
}
