import type { Cell, TableBlock } from "../types";
import Editable from "./Editable";

interface Props {
  table: TableBlock;
  kind: "demo" | "nota";
  onChange?: (t: TableBlock) => void;
}

function rowSpanDe(t: TableBlock, r: number, c: number): number {
  let n = 1;
  while (t.rows[r + n]?.cells[c]?.vmerge === "continue") n++;
  return n;
}

export default function TableView({ table, kind, onChange }: Props) {
  function editar(r: number, c: number, text: string) {
    onChange?.({
      ...table,
      rows: table.rows.map((row, i) => i !== r ? row : {
        ...row, cells: row.cells.map((cell, j) => (j === c ? { ...cell, text } : cell)),
      }),
    });
  }
  const alinhar = (cell: Cell, c: number) => (cell.align !== "left" ? cell.align : c === 0 ? "left" : "right");

  // colunas AH (%) e AV (%) recebem tinta nas tabelas das notas; a última linha de dados leva a regra dupla
  const tinta = new Set<number>();
  const cab = table.rows.find((r) => r.role === "header");
  if (kind === "nota" && table.numero != null && cab) {
    let col = 0;
    cab.cells.forEach((c) => { if (/^A[HV]\b/.test(c.text.trim())) tinta.add(col); col += c.span; });
  }
  let ultima = table.rows.length - 1;
  while (ultima > 0 && table.rows[ultima].cells[0]?.text.trim().startsWith("Fonte")) ultima--;
  const minLargura = Math.max(table.widths.length, 2) * (kind === "demo" ? 92 : 78);  // evita colunas espremidas/sobrepostas
  return (
    <div className="rolagem">
    <table className={`tbl tbl-${kind === "nota" && table.numero == null ? "plana" : kind}`} style={{ minWidth: minLargura }}>
      {kind === "nota" && table.numero != null && (
        <caption>
          <span><span className="etiqueta">Tabela {table.numero}</span> — {table.caption}</span>
          <span className="unidade">R$ milhares</span>
        </caption>
      )}
      <tbody>
        {table.rows.map((row, r) => (
          <tr key={r} className={`row-${row.role}${r === ultima && row.role !== "header" ? " ultima" : ""}`}>
            {row.cells.map((cell, c) => cell.vmerge === "continue" ? null : (
              <td key={c} colSpan={cell.span} className={tinta.has(c) && row.role !== "header" && r !== ultima ? "tinta" : undefined} rowSpan={cell.vmerge === "restart" ? rowSpanDe(table, r, c) : 1}
                style={{ textAlign: alinhar(cell, c), paddingLeft: c === 0 && cell.indent ? cell.indent / 20 + 4 : undefined,
                  fontWeight: cell.bold || row.role === "header" ? 700 : 400, fontStyle: cell.italic ? "italic" : undefined }}>
                {cell.link && cell.text
                  ? <a className="ne-link" href={`#bloco-${cell.link}`} data-testid={`ne-${table.id}-${r}-${c}`}>{cell.text}</a>
                  : <Editable value={cell.text} multiline={false} onChange={(v) => editar(r, c, v)}
                      testId={`cell-${table.id}-${r}-${c}`} readOnly={!onChange} />}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
      {table.fonte && <tfoot><tr><td colSpan={99} className="fonte">{table.fonte}</td></tr></tfoot>}
    </table>
    </div>
  );
}
