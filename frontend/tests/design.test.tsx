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
});
