import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "./api";
import { armazenamentoPersistente, carregar, gravar } from "./storage";
import { LIMITE_BYTES, ORDEM_FONTES, type ErroArquivo, type Project, type TipoFonte } from "./types";

export function faltantes(p: Project | null): TipoFonte[] {
  return ORDEM_FONTES.filter((t) => !p?.fontes[t]);
}

export function useProject() {
  const [projeto, setProjetoState] = useState<Project | null>(null);
  const [salvo, setSalvo] = useState<Project | null>(null);
  const [dirty, setDirty] = useState(false);
  const [persistente, setPersistente] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const ref = useRef<Project | null>(null);

  const aplicar = useCallback((p: Project, sujo: boolean) => {
    ref.current = p;
    setProjetoState(p);
    setDirty(sujo);
  }, []);

  useEffect(() => {
    let vivo = true;
    (async () => {
      const guardado = await carregar();
      if (!vivo) return;
      setPersistente(armazenamentoPersistente());
      if (guardado) {
        setSalvo(guardado);
        aplicar(guardado, false);
        return;
      }
      try {
        const novo = await api.criarProjeto();
        if (vivo) aplicar(novo, false);
      } catch (e) {
        if (vivo) setErro((e as Error).message);
      }
    })();
    return () => { vivo = false; };
  }, [aplicar]);

  const setProjeto = useCallback((p: Project) => aplicar(p, true), [aplicar]);

  const salvar = useCallback(async () => {
    if (!ref.current) return;
    try {
      const r = await api.renumerar(ref.current);
      const ok = await gravar(r);
      setPersistente(ok && armazenamentoPersistente());
      setSalvo(r);
      aplicar(r, false);
      setErro(null);
    } catch (e) {
      setErro((e as Error).message);
    }
  }, [aplicar]);

  const enviarArquivos = useCallback(async (arquivos: File[]): Promise<ErroArquivo[]> => {
    const erros: ErroArquivo[] = [];
    let algum = false;
    for (const f of arquivos) {
      if (f.size > LIMITE_BYTES) {
        erros.push({ arquivo: f.name, mensagem: "Arquivo acima de 4 MB" });
        continue;
      }
      if (!ref.current) break;
      const r = await api.enviarFonte(ref.current, f);
      if (r.erro || !r.projeto) {
        erros.push({ arquivo: f.name, mensagem: r.erro ?? "Erro desconhecido" });
        continue;
      }
      aplicar(r.projeto, true);
      algum = true;
    }
    if (algum) await salvar();
    return erros;
  }, [aplicar, salvar]);

  const baixar = useCallback(async () => {
    if (!salvo) throw new Error("Salve o projeto antes de baixar");
    const { blob, nome } = await api.exportar(salvo);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = nome;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, [salvo]);

  const novoProjeto = useCallback(async () => {
    const novo = await api.criarProjeto();
    await gravar(novo);
    setSalvo(null);
    aplicar(novo, false);
  }, [aplicar]);

  return { projeto, salvo, dirty, persistente, erro, setProjeto, salvar, enviarArquivos, baixar, novoProjeto };
}
