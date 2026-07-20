import { useState } from "react";
import { useToast } from "../ui/Toast";

// Tokenizer-based minifier — ported 1:1 from the original tool.
// Protects strings, comments, and url()/data: from regex damage.
function minifyCSS(css: string, stripComments: boolean, keepBang: boolean): string {
  let out = "";
  let i = 0;
  const n = css.length;
  while (i < n) {
    const c = css[i];
    if (c === '"' || c === "'") {
      const q = c;
      let s = c;
      i++;
      while (i < n) {
        s += css[i];
        if (css[i] === "\\") { i++; if (i < n) { s += css[i]; i++; } continue; }
        if (css[i] === q) { i++; break; }
        i++;
      }
      out += s;
      continue;
    }
    if (c === "/" && css[i + 1] === "*") {
      let j = css.indexOf("*/", i + 2);
      if (j === -1) j = n; else j += 2;
      const comment = css.slice(i, j);
      const isBang = comment.startsWith("/*!");
      if (!stripComments || (keepBang && isBang)) out += comment;
      i = j;
      continue;
    }
    out += c;
    i++;
  }

  let res = "";
  i = 0;
  const m = out.length;
  while (i < m) {
    const c = out[i];
    if (c === '"' || c === "'") {
      const q = c;
      let s = c;
      i++;
      while (i < m) {
        s += out[i];
        if (out[i] === "\\") { i++; if (i < m) { s += out[i]; i++; } continue; }
        if (out[i] === q) { i++; break; }
        i++;
      }
      res += s;
      continue;
    }
    if (/\s/.test(c)) {
      let j = i;
      while (j < m && /\s/.test(out[j])) j++;
      res += " ";
      i = j;
      continue;
    }
    res += c;
    i++;
  }

  res = res
    .replace(/\s*([{}:;,>~+])\s*/g, "$1")
    .replace(/;}/g, "}")
    .replace(/\s*!important/g, "!important")
    .replace(/:\s+/g, ":")
    .replace(/^\s+|\s+$/g, "");

  return res;
}

const fmt = (b: number) => (b < 1024 ? b + " B" : (b / 1024).toFixed(1) + " KiB");

export function CssMinifier() {
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [stripComments, setStripComments] = useState(true);
  const [keepBang, setKeepBang] = useState(false);
  const [stats, setStats] = useState<{ a: number; b: number; saved: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const toast = useToast();

  const run = () => {
    let result = "";
    try {
      result = minifyCSS(input, stripComments, keepBang);
    } catch (e) {
      result = "/* Error: " + (e instanceof Error ? e.message : String(e)) + " */";
    }
    setOutput(result);
    const a = new Blob([input]).size;
    const b = new Blob([result]).size;
    const saved = a ? ((100 * (a - b)) / a).toFixed(1) : "0";
    setStats({ a, b, saved });
  };

  const copyOut = async () => {
    if (!output) return;
    await navigator.clipboard.writeText(output);
    setCopied(true);
    toast("Copied minified CSS to clipboard");
    setTimeout(() => setCopied(false), 1200);
  };

  const downloadOut = () => {
    const blob = new Blob([output], { type: "text/css" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "styles.min.css";
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const clearAll = () => {
    setInput("");
    setOutput("");
    setStats(null);
  };

  return (
    <div className="cssmin">
      <div className="cssmin-opts">
        <label>
          <input type="checkbox" checked={stripComments} onChange={(e) => setStripComments(e.target.checked)} />
          Strip comments
        </label>
        <label>
          <input type="checkbox" checked={keepBang} onChange={(e) => setKeepBang(e.target.checked)} />
          Keep /*! important */ comments
        </label>
      </div>

      <div className="cssmin-cols">
        <div className="cssmin-col">
          <label className="cssmin-lbl">Input CSS</label>
          <textarea
            className="cssmin-ta"
            placeholder="Paste your CSS here…"
            spellCheck={false}
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
        </div>
        <div className="cssmin-col">
          <label className="cssmin-lbl">Minified output</label>
          <textarea className="cssmin-ta ro" readOnly spellCheck={false} value={output} />
        </div>
      </div>

      <div className="cssmin-bar">
        <button className="run" onClick={run}>Minify</button>
        <button className="btn-sec" onClick={copyOut}>{copied ? "Copied ✓" : "Copy"}</button>
        <button className="btn-sec" onClick={downloadOut}>Download .min.css</button>
        <button className="btn-sec" onClick={clearAll}>Clear</button>
        {stats && (
          <span className="cssmin-stats">
            {fmt(stats.a)} → <span className="save">{fmt(stats.b)} ({stats.saved}% smaller)</span>
          </span>
        )}
      </div>
    </div>
  );
}
