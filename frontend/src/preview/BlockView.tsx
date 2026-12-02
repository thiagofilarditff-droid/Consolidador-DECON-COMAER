import { textoDoParagrafo } from "../blocks";
import type { Block, TableBlock } from "../types";
import Editable from "./Editable";
import TableView from "./TableView";

interface Props {
  bloco: Block;
  readOnly?: boolean;
  onChange?: (b: Block) => void;
}

export default function BlockView({ bloco, readOnly, onChange }: Props) {
  const editavel = !readOnly && !!onChange;
  if (bloco.kind === "heading") {
    const Tag = bloco.level === 1 ? "h2" : "h3";
    return (
      <div data-bloco id={`bloco-${bloco.id}`}>
        <Tag className={`nota-h${bloco.level}`}>
          {bloco.numero && <span className="num">{bloco.numero}. </span>}
          <Editable value={bloco.text} readOnly={!editavel} onChange={(v) => onChange?.({ ...bloco, text: v })} />
        </Tag>
      </div>
    );
  }
  if (bloco.kind === "paragraph") {
    const texto = textoDoParagrafo(bloco.runs);
    return (
      <div data-bloco id={`bloco-${bloco.id}`} className={`paragrafo${bloco.pendencias.length ? " pendente" : ""}`}>
        <Editable value={texto} multiline readOnly={!editavel} testId={`par-${bloco.id}`}
          onChange={(v) => onChange?.({
            ...bloco, runs: [{ text: v, bold: bloco.runs[0]?.bold ?? false, italic: bloco.runs[0]?.italic ?? false }],
          })} />
      </div>
    );
  }
  return (
    <div data-bloco id={`bloco-${bloco.id}`} className="tabela-bloco">
      <TableView table={bloco} kind="nota" onChange={editavel ? (t: TableBlock) => onChange?.(t) : undefined} />
    </div>
  );
}
