import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { set } from "idb-keyval";
import { describe, expect, it } from "vitest";
import App from "../src/App";
import { mockFetch, PROJETO } from "./helpers";

const CHAVE = "consolidador.projeto";

async function abrirPrevia() {
  await set(CHAVE, PROJETO);
  mockFetch();
  render(<App />);
  await userEvent.click(await screen.findByRole("tab", { name: /prévia e edição/i }));
  await screen.findByTestId("folha");
}

describe("aba Prévia e edição", () => {
  it("mostra a nota 21 e a legenda da tabela 34", async () => {
    await abrirPrevia();
    expect(screen.getByRole("heading", { name: /21\.\s*Demonstração das Mutações do Patrimônio Líquido/ })).toBeInTheDocument();
    expect(screen.getAllByText(/Tabela 34 —/).length).toBeGreaterThan(0);
  });

  it("capa mostra o trimestre do projeto", async () => {
    await abrirPrevia();
    expect(within(screen.getByTestId("capa")).getByText(/3º Trimestre de 2026/)).toBeInTheDocument();
  });

  it("editar uma célula da demonstração marca alterações não salvas", async () => {
    await abrirPrevia();
    const id = PROJETO.fontes.BP.demo_tables[0].id;
    const cel = screen.getByTestId(`cell-${id}-1-2`);
    cel.textContent = "999";
    fireEvent.blur(cel);
    expect(screen.getByRole("button", { name: /salvar alterações/i })).toBeEnabled();
    expect(screen.getByTestId(`cell-${id}-1-2`)).toHaveTextContent("999");
  });

  it("colar HTML insere apenas texto puro", async () => {
    await abrirPrevia();
    const bloco = PROJETO.fontes.BF.notas.find((b: any) => b.kind === "paragraph");
    const el = screen.getByTestId(`par-${bloco.id}`);
    fireEvent.paste(el, { clipboardData: { getData: (t: string) => (t === "text/plain" ? "x" : "<b>x</b>") } });
    expect(el.querySelector("b")).toBeNull();
    expect(el.textContent).toContain("x");
  });

  it("parágrafo com pendência recebe a classe pendente e aparece no painel", async () => {
    await abrirPrevia();
    const bloco = PROJETO.fontes.DVP.notas.find((b: any) => b.kind === "paragraph" && b.pendencias.length);
    expect(screen.getByTestId(`par-${bloco.id}`).closest("[data-bloco]")).toHaveClass("pendente");
    const painel = screen.getByRole("complementary", { name: /pendências e avisos/i });
    expect(within(painel).getAllByRole("listitem").length).toBeGreaterThan(0);
  });

  it("a classe da paleta aparece na folha", async () => {
    await abrirPrevia();
    expect(screen.getByTestId("folha")).toHaveClass("paleta-azul");
  });

  it("o número da coluna NE é um link para o título da nota", async () => {
    await abrirPrevia();
    const t = PROJETO.fontes.BP.demo_tables[0];
    const r = t.rows.findIndex((x: any) => x.cells[0].text.trim() === "Caixa e Equivalentes de Caixa");
    const link = screen.getByTestId(`ne-${t.id}-${r}-1`);
    expect(link).toHaveTextContent("1");
    const alvo = t.rows[r].cells[1].link;
    expect(link).toHaveAttribute("href", `#bloco-${alvo}`);
    expect(document.getElementById(`bloco-${alvo}`)).not.toBeNull();
  });
});
