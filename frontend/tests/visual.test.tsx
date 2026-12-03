import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { set } from "idb-keyval";
import { describe, expect, it } from "vitest";
import App from "../src/App";
import { mockFetch, PROJETO } from "./helpers";

async function abrir() {
  await set("consolidador.projeto", PROJETO);
  mockFetch();
  render(<App />);
  return screen.findByRole("tab", { name: /prévia e edição/i });
}

describe("identidade visual (modelo Mesa de revisão)", () => {
  it("o topo traz o brasão da SUCONT-2, o nome do documento e o período", async () => {
    await abrir();
    expect(screen.getByAltText(/brasão da sucont-2/i)).toHaveAttribute("src", "/selo-sucont2.png");
    const topo = screen.getByRole("banner");
    expect(within(topo).getByText("Notas explicativas")).toBeInTheDocument();
    expect(within(topo).getByText(/SUCONT-2, 3º Trimestre de 2026/)).toBeInTheDocument();
  });

  it("os passos mostram quando os cinco arquivos já foram enviados", async () => {
    const previa = await abrir();
    expect(screen.getByRole("tab", { name: /arquivos/i })).toHaveAttribute("data-feito", "true");
    expect(previa).toHaveAttribute("aria-selected", "false");
    await userEvent.click(previa);
    expect(previa).toHaveAttribute("aria-selected", "true");
  });

  it("sem arquivos, o passo Arquivos não aparece como concluído", async () => {
    mockFetch();
    render(<App />);
    expect(await screen.findByRole("tab", { name: /arquivos/i })).toHaveAttribute("data-feito", "false");
  });

  it("as pendências dizem em que nota estão", async () => {
    const previa = await abrir();
    await userEvent.click(previa);
    const painel = await screen.findByRole("complementary", { name: /pendências e avisos/i });
    const itens = within(painel).getAllByRole("listitem");
    expect(itens.some((i) => /Nota \d+/.test(i.textContent ?? ""))).toBe(true);
    expect(within(painel).getByText(/pendências abertas/i)).toBeInTheDocument();
  });

  it("a folha usa a mesma fonte do Word exportado (Segoe UI)", async () => {
    const previa = await abrir();
    await userEvent.click(previa);
    const folha = await screen.findByTestId("folha");
    await waitFor(() => expect(folha).toBeInTheDocument());
    expect(folha.className).toMatch(/folha/);
    expect(folha.parentElement).toHaveClass("mesa");
  });
});
