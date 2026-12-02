import type { Periodo } from "./types";

export const rotuloPeriodo = (p: Periodo) => `${p.trimestre}º Trimestre de ${p.ano}`;
