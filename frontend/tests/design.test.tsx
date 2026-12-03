import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { set } from "idb-keyval";
import { describe, expect, it } from "vitest";
import App from "../src/App";
import { mockFetch, PROJETO } from "./helpers";

async function abrirDesign() {
  await set("consolidador.projeto", PROJETO);
  mockFetch();
  render(<App />);
  await userEvent.click(await screen.findByRole("tab", { name: /design/i }));
  return screen.findAllByRole("radio");
}

describe("aba Design", () => {
  it("mostra 3 paletas e a azul vem selecionada com selo Padrão", async () => {
    const cartoes = await abrirDesign();
    expect(cartoes).toHaveLength(3);
    expect(screen.getByRole("radio", { name: /azul e branco/i })).toBeChecked();
    expect(screen.getByText("Padrão")).toBeInTheDocument();
  });

  it("escolher Verde e Branco altera a paleta e habilita Salvar alterações", async () => {
    await abrirDesign();
    expect(screen.getByRole("button", { name: /salvar alterações/i })).toBeDisabled();
    await userEvent.click(screen.getByRole("radio", { name: /verde e branco/i }));
    expect(screen.getByRole("radio", { name: /verde e branco/i })).toBeChecked();
    expect(screen.getByRole("button", { name: /salvar alterações/i })).toBeEnabled();
    await userEvent.click(screen.getByRole("tab", { name: /prévia e edição/i }));
    expect(await screen.findByTestId("folha")).toHaveClass("paleta-verde");
  });

  it("cada cartão mostra uma amostra completa: título da nota com barra, etiqueta, tinta e regra dupla", async () => {
    await abrirDesign();
    const cartoes = document.querySelectorAll(".cartao");
    expect(cartoes).toHaveLength(3);
    cartoes.forEach((c) => {
      expect(c.querySelector(".miniatura h3.nota-h1")).toHaveTextContent(/Intangível/);
      expect(c.querySelector(".miniatura .etiqueta")).not.toBeNull();
      expect(c.querySelector(".miniatura td.tinta")).not.toBeNull();
      expect(c.querySelectorAll(".miniatura tr.ultima").length).toBe(2);  // quadro da demonstração e tabela da nota
    });
  });

  it("as três amostras de cor do cartão são a faixa, o escuro das notas e a tinta", async () => {
    await abrirDesign();
    const cores = [...document.querySelectorAll(".cartao")[1].querySelectorAll(".cor")].map((e) => (e as HTMLElement).title);
    expect(cores).toEqual(["demo_header_fill", "escuro", "tinta"]);
  });
});
