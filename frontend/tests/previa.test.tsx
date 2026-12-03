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

  describe("painel de navegação por título", () => {
    it("lista as seções e os títulos das notas, com os mesmos números do documento", async () => {
      await abrirPrevia();
      const nav = screen.getByRole("navigation", { name: /navegação por título/i });
      const dmpl = within(nav).getByRole("link", { name: /21\.\s*Demonstração das Mutações do Patrimônio Líquido/ });
      expect(dmpl).toHaveAttribute("href", "#bloco-dmpl-h1");
      expect(within(nav).getByRole("link", { name: /17\.1\.\s*Receitas Correntes/ })).toBeInTheDocument();
      for (const nome of [/^Sumário$/, /^Lista de siglas$/, /^Apresentação$/, /^Demonstrações contábeis$/, /^Notas explicativas$/]) {
        expect(within(nav).getByRole("link", { name: nome })).toBeInTheDocument();
      }
    });

    it("todo link do painel aponta para um elemento que existe na prévia", async () => {
      await abrirPrevia();
      const nav = screen.getByRole("navigation", { name: /navegação por título/i });
      const links = within(nav).getAllByRole("link");
      expect(links.length).toBeGreaterThan(40);
      for (const a of links) {
        expect(document.getElementById(a.getAttribute("href")!.slice(1))).not.toBeNull();
      }
    });

    it("o campo de busca filtra os títulos", async () => {
      await abrirPrevia();
      const nav = screen.getByRole("navigation", { name: /navegação por título/i });
      await userEvent.type(within(nav).getByRole("searchbox", { name: /buscar título/i }), "receitas");
      expect(within(nav).getByRole("link", { name: /17\.1\.\s*Receitas Correntes/ })).toBeInTheDocument();
      expect(within(nav).queryByRole("link", { name: /Estoques/ })).toBeNull();
    });
  });

  it("tabelas das notas no estilo faixa: etiqueta, colunas AH/AV com tinta e última linha com regra", async () => {
    await abrirPrevia();
    const folha = screen.getByTestId("folha");
    const tabela = folha.querySelector("#sec-notas table.tbl-nota") as HTMLElement;
    expect(within(tabela).getByText(/^Tabela 1$/)).toHaveClass("etiqueta");
    expect(tabela.querySelectorAll("tr.ultima")).toHaveLength(1);
    expect(tabela.querySelectorAll("td.tinta").length).toBeGreaterThan(0);
    expect(tabela.querySelector("tr.row-header td.tinta")).toBeNull();
    expect(tabela.querySelector("tr.ultima td.tinta")).toBeNull();
  });

  it("os títulos das notas recebem a barra lateral da paleta", async () => {
    await abrirPrevia();
    const h = screen.getByRole("heading", { name: /21\.\s*Demonstração das Mutações/ });
    expect(h).toHaveClass("nota-h1");
  });
});
