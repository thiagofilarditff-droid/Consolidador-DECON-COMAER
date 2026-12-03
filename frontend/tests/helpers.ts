import { vi } from "vitest";
import projeto from "./fixtures/projeto.json";
import vazio from "./fixtures/vazio.json";
import estatico from "./fixtures/estatico.json";

export const PROJETO = projeto as any;
export const VAZIO = vazio as any;
export const ESTATICO = estatico as any;

export const PALETAS = [
  { id: "azul", nome: "Azul e Branco (padrão)", cores: { demo_header_fill: "285F98", escuro: "1F3A73", tinta: "F1F5FB" } },
  { id: "verde", nome: "Verde e Branco", cores: { demo_header_fill: "1E6B52", escuro: "174F3D", tinta: "EEF6F2" } },
  { id: "grafite", nome: "Grafite e Branco", cores: { demo_header_fill: "3A3F47", escuro: "2A313C", tinta: "F1F3F5" } },
];

const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

/** fetch falso: roteia por caminho; `extra` permite sobrescrever rotas. */
export function mockFetch(extra: Record<string, (init?: RequestInit) => Promise<Response>> = {}) {
  const chamadas: { url: string; init?: RequestInit }[] = [];
  const fn = vi.fn((url: string, init?: RequestInit) => {
    chamadas.push({ url, init });
    if (extra[url]) return extra[url](init);
    if (url === "/api/projetos") return json(VAZIO, 201);
    if (url === "/api/paletas") return json(PALETAS);
    if (url === "/api/estatico") return json(ESTATICO);
    if (url === "/api/renumerar") return Promise.resolve(new Response(init!.body as string, { status: 200 }));
    return json({ detail: "rota não mockada: " + url }, 404);
  });
  vi.stubGlobal("fetch", fn);
  return { fn, chamadas };
}
export { json };
