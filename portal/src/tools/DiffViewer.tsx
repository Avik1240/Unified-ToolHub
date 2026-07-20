import { useState } from "react";

type Row = { t: "eq" | "add" | "del"; text: string };

function diffLines(a: string[], b: string[]): Row[] {
  const n = a.length, m = b.length;
  const dp = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--)
    for (let j = m - 1; j >= 0; j--)
      dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
  const out: Row[] = [];
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (a[i] === b[j]) { out.push({ t: "eq", text: a[i] }); i++; j++; }
    else if (dp[i + 1][j] >= dp[i][j + 1]) { out.push({ t: "del", text: a[i] }); i++; }
    else { out.push({ t: "add", text: b[j] }); j++; }
  }
  while (i < n) out.push({ t: "del", text: a[i++] });
  while (j < m) out.push({ t: "add", text: b[j++] });
  return out;
}

export function DiffViewer() {
  const [left, setLeft] = useState("");
  const [right, setRight] = useState("");
  const [rows, setRows] = useState<Row[] | null>(null);

  const compare = () => setRows(diffLines(left.split("\n"), right.split("\n")));
  const stats = rows ? {
    add: rows.filter((r) => r.t === "add").length,
    del: rows.filter((r) => r.t === "del").length,
  } : null;

  return (
    <div className="toolwrap">
      <div className="io2">
        <div className="io-col"><label className="io-lbl">Original</label>
          <textarea className="ta" spellCheck={false} value={left} onChange={(e) => setLeft(e.target.value)} placeholder="Paste original text…" /></div>
        <div className="io-col"><label className="io-lbl">Changed</label>
          <textarea className="ta" spellCheck={false} value={right} onChange={(e) => setRight(e.target.value)} placeholder="Paste changed text…" /></div>
      </div>
      <div className="toolbar">
        <button className="run" onClick={compare}>Compare</button>
        {stats && <span className="muted spacer" style={{ fontSize: 13 }}><span className="pill-ok">+{stats.add}</span> &nbsp; <span className="pill-err">−{stats.del}</span></span>}
      </div>
      {rows && (
        <div className="result">
          <h4>Diff</h4>
          <pre className="codeblock diff">
            {rows.map((r, k) => (
              <div key={k} className={`diff-${r.t}`}>{r.t === "add" ? "+ " : r.t === "del" ? "− " : "  "}{r.text || " "}</div>
            ))}
          </pre>
        </div>
      )}
    </div>
  );
}
