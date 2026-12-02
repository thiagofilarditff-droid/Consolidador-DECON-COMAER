import { useEffect, useRef, type KeyboardEvent, type ClipboardEvent } from "react";

interface Props {
  value: string;
  onChange: (v: string) => void;
  readOnly?: boolean;
  multiline?: boolean;
  className?: string;
  testId?: string;
}

/** Campo de texto puro editável no próprio lugar (contentEditable). */
export default function Editable({ value, onChange, readOnly, multiline, className, testId }: Props) {
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (ref.current && ref.current.textContent !== value) ref.current.textContent = value;
  }, [value]);

  function colar(e: ClipboardEvent<HTMLSpanElement>) {
    e.preventDefault();
    const texto = e.clipboardData.getData("text/plain");
    if (typeof document.execCommand === "function" && document.execCommand("insertText", false, texto)) return;
    ref.current?.append(document.createTextNode(texto));
  }

  function tecla(e: KeyboardEvent<HTMLSpanElement>) {
    if (e.key === "Enter" && !multiline) {
      e.preventDefault();
      (e.target as HTMLElement).blur();
    }
  }

  if (readOnly) return <span className={className} data-testid={testId}>{value}</span>;
  return (
    <span
      ref={ref}
      className={`${className ?? ""} editavel${value === "" ? " vazio" : ""}`}
      data-testid={testId}
      contentEditable={"plaintext-only" as unknown as boolean}
      suppressContentEditableWarning
      spellCheck={false}
      onPaste={colar}
      onKeyDown={tecla}
      onBlur={(e) => {
        const novo = e.currentTarget.textContent ?? "";
        if (novo !== value) onChange(novo);
      }}
    >
      {value}
    </span>
  );
}
