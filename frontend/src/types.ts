// Espelho manual de backend/app/model.py
export type TipoFonte = "BP" | "DVP" | "BO" | "BF" | "DFC";
export const ORDEM_FONTES: TipoFonte[] = ["BP", "DVP", "BO", "BF", "DFC"];
export type PaletaId = "azul" | "verde" | "grafite";

export interface Run { text: string; bold: boolean; italic: boolean }
export interface Cell {
  text: string; bold: boolean; italic: boolean;
  align: "left" | "center" | "right"; indent: number; span: number; vmerge: "restart" | "continue" | null;
  ne_ref: string | null; link: string | null;
}
export interface Row { role: "header" | "total" | "body"; cells: Cell[] }
export interface TableBlock {
  kind: "table"; id: string; caption: string | null; fonte: string | null;
  widths: number[]; rows: Row[]; numero: number | null;
}
export interface HeadingBlock { kind: "heading"; id: string; level: 1 | 2; text: string; numero: string | null; origem_numero: string | null }
export interface ParagraphBlock { kind: "paragraph"; id: string; runs: Run[]; pendencias: string[] }
export type Block = HeadingBlock | ParagraphBlock | TableBlock;

export interface Aviso { nivel: "info" | "alerta" | "erro"; origem: string; mensagem: string; block_id: string | null }
export interface Periodo { trimestre: number; ano: number }
export interface Fonte { tipo: TipoFonte; arquivo: string; demo_tables: TableBlock[]; notas: Block[] }
export interface Project {
  versao: number;
  id: string; criado_em: string; salvo_em: string | null;
  periodo: Periodo | null; periodo_detectado: Periodo | null; periodo_manual: boolean;
  paleta: PaletaId;
  fontes: Partial<Record<TipoFonte, Fonte>>;
  dmpl_tabela: TableBlock; dmpl_notas: Block[]; avisos: Aviso[];
}
export interface PaletaInfo { id: PaletaId; nome: string; cores: Record<string, string | null> }
export type Estatico = Record<"capa" | "siglas" | "apresentacao" | "base_preparacao", Block[]>;
export interface ErroArquivo { arquivo: string; mensagem: string }
export const LIMITE_BYTES = 4 * 1024 * 1024;
