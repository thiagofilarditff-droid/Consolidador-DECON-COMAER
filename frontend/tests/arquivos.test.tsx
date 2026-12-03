import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { get, set } from "idb-keyval";
import { describe, expect, it } from "vitest";
import App from "../src/App";
import { json, mockFetch, PROJETO } from "./helpers";

const CHAVE = "consolidador.projeto";

describe("aba Arquivos", () => {
  it("projeto vazio: 5 fontes pendentes e download desabilitado", async () => {
    mockFetch();
    render(<App />);
    await waitFor(() => expect(screen.getByTestId("fonte-BP")).toBeInTheDocument());
    for (const t of ["BP", "DVP", "BO", "BF", "DFC"]) {
      expect(within(screen.getByTestId(`fonte-${t}`)).getByText(/pendente/i)).toBeInTheDocument();
    }
    expect(screen.getByRole("button", { name: /baixar word/i })).toBeDisabled();
  });

  it("alterar o trimestre habilita Salvar alterações", async () => {
    await set(CHAVE, PROJETO);
    mockFetch();
    render(<App />);
    const botao = await screen.findByRole("button", { name: /salvar alterações/i });
    expect(botao).toBeDisabled();
    await userEvent.selectOptions(await screen.findByLabelText(/trimestre/i), "4");
    expect(botao).toBeEnabled();
  });

  it("salvar grava no IndexedDB e sobrevive a recarregar a página", async () => {
    await set(CHAVE, PROJETO);
    const { fn } = mockFetch();
    const { unmount } = render(<App />);
    await userEvent.selectOptions(await screen.findByLabelText(/trimestre/i), "4");
    await userEvent.click(screen.getByRole("button", { name: /salvar alterações/i }));
    await waitFor(async () => expect((await get(CHAVE)).periodo.trimestre).toBe(4));
    expect((await get(CHAVE)).periodo_manual).toBe(true);
    unmount();
    render(<App />);
    expect(await screen.findByLabelText(/trimestre/i)).toHaveValue("4");
    expect(fn.mock.calls.filter(([u]) => u === "/api/projetos")).toHaveLength(0);
  });

  it("Baixar Word usa o projeto salvo: depois de editar sem salvar fica desabilitado", async () => {
    await set(CHAVE, PROJETO);
    mockFetch();
    render(<App />);
    const baixar = await screen.findByRole("button", { name: /baixar word/i });
    await waitFor(() => expect(baixar).toBeEnabled());
    await userEvent.selectOptions(screen.getByLabelText(/trimestre/i), "2");
    expect(baixar).toBeDisabled();
  });

  it("upload com 413 mostra 'Arquivo acima de 4 MB' junto ao nome", async () => {
    mockFetch({ "/api/fontes": () => json({ projeto: PROJETO, erro: "Arquivo acima de 4 MB" }, 413) });
    render(<App />);
    const input = await screen.findByTestId("input-arquivos");
    const arq = new File(["x"], "BP_grande.docx");
    await userEvent.upload(input, arq);
    expect(await screen.findByText(/BP_grande\.docx/)).toBeInTheDocument();
    expect(await screen.findByText(/Arquivo acima de 4 MB/)).toBeInTheDocument();
  });

  it("explica como preencher os números de página do Sumário no Word", async () => {
    mockFetch();
    render(<App />);
    expect(await screen.findByText(/aperte F9/i)).toBeInTheDocument();
  });
});
