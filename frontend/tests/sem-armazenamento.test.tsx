import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { mockFetch } from "./helpers";

vi.mock("idb-keyval", () => ({
  get: () => Promise.reject(new Error("bloqueado")),
  set: () => Promise.reject(new Error("bloqueado")),
  clear: () => Promise.resolve(),
}));

describe("sem IndexedDB", () => {
  it("renderiza e avisa que as alterações não serão mantidas", async () => {
    mockFetch();
    const { default: App } = await import("../src/App");
    render(<App />);
    expect(await screen.findByText(/não serão mantidas ao fechar a página/i)).toBeInTheDocument();
    expect(await screen.findByTestId("fonte-BP")).toBeInTheDocument();
  });
});
