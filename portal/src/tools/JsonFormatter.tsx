import { useState } from "react";
import { LuSparkles, LuFoldVertical, LuTrash2, LuCopy, LuClipboardPaste, LuLock } from "react-icons/lu";
import { useToast } from "../ui/Toast";

function sortDeep(v: any): any {
  if (Array.isArray(v)) return v.map(sortDeep);
  if (v && typeof v === "object") return Object.keys(v).sort().reduce((o: any, k) => { o[k] = sortDeep(v[k]); return o; }, {});
  return v;
}
function highlight(json: string): string {
  const esc = json.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  return esc.replace(
    /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false)\b|\bnull\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
    (m) => {
      let cls = "j-num";
      if (/^"/.test(m)) cls = /:$/.test(m) ? "j-key" : "j-str";
      else if (/true|false/.test(m)) cls = "j-bool";
      else if (/null/.test(m)) cls = "j-null";
      return `<span class="${cls}">${m}</span>`;
    }
  );
}

export function JsonFormatter() {
  const toast = useToast();
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [indent, setIndent] = useState("2");
  const [sortKeys, setSortKeys] = useState(false);
  const [status, setStatus] = useState<{ ok: boolean } | null>(null);
  const [stats, setStats] = useState<{ ms: number; chars: number }>({ ms: 0, chars: 0 });

  const parse = () => { const d = JSON.parse(input); return sortKeys ? sortDeep(d) : d; };
  const build = (minify: boolean) => {
    const t0 = performance.now();
    try {
      const out = minify ? JSON.stringify(parse()) : JSON.stringify(parse(), null, indent === "tab" ? "\t" : Number(indent));
      setOutput(out); setStatus({ ok: true });
      setStats({ ms: Math.max(1, Math.round(performance.now() - t0)), chars: out.length });
    } catch (e) {
      setOutput(""); setStatus({ ok: false }); setStats({ ms: 0, chars: 0 });
      toast(e instanceof Error ? e.message : "Invalid JSON", "error");
    }
  };
  const paste = async () => { try { setInput(await navigator.clipboard.readText()); } catch { toast("Clipboard blocked", "error"); } };
  const copy = async () => { if (!output) return; await navigator.clipboard.writeText(output); toast("Copied JSON to clipboard"); };
  const download = () => {
    const b = new Blob([output], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "data.json"; a.click(); URL.revokeObjectURL(a.href);
  };
  const clear = () => { setInput(""); setOutput(""); setStatus(null); setStats({ ms: 0, chars: 0 }); };

  return (
    <div className="toolwrap wide">
      <div className="tool-actions">
        <div className="subcontrols">
          <label className="field small" style={{ minWidth: 108 }}>
            <span>Indent</span>
            <select value={indent} onChange={(e) => setIndent(e.target.value)}>
              <option value="2">2 spaces</option><option value="4">4 spaces</option><option value="tab">Tab</option>
            </select>
          </label>
          <label className="field checkbox"><input type="checkbox" checked={sortKeys} onChange={(e) => setSortKeys(e.target.checked)} /><span style={{ textTransform: "none", color: "var(--text)" }}>Sort keys</span></label>
        </div>
        <div className="action-btns">
          <button className="btn-sec" onClick={clear}><LuTrash2 size={15} /> Clear</button>
          <button className="btn-sec" onClick={() => build(true)}><LuFoldVertical size={15} /> Minify</button>
          <button className="run" onClick={() => build(false)}><LuSparkles size={15} /> Format</button>
        </div>
      </div>

      <div className="editor-grid">
        <div className="editor-panel">
          <div className="editor-head"><span>Source JSON</span><button className="linkbtn" onClick={paste}><LuClipboardPaste size={14} /> Paste</button></div>
          <textarea className="editor-ta" placeholder='Paste your JSON here… {"key": "value"}' spellCheck={false} value={input} onChange={(e) => setInput(e.target.value)} />
        </div>
        <div className="editor-panel">
          <div className="editor-head"><span>Formatted result</span><button className="linkbtn" onClick={copy} disabled={!output}><LuCopy size={14} /> Copy</button></div>
          {output
            ? <pre className="editor-pre json" dangerouslySetInnerHTML={{ __html: highlight(output) }} />
            : <pre className="editor-pre json empty">Formatted output appears here…</pre>}
        </div>
      </div>

      <div className="statusbar">
        <div className="statusbar-metrics">
          <div className="sb-metric"><span className="stat-label">Execution</span><strong className="tone-c">{stats.ms}ms</strong></div>
          <div className="sb-metric"><span className="stat-label">Characters</span><strong className="tone-v">{stats.chars.toLocaleString()}</strong></div>
          <div className="sb-metric"><span className="stat-label">Status</span>{status ? <span className={`sb-status ${status.ok ? "ok" : "err"}`}>{status.ok ? "VALID" : "INVALID"}</span> : <span className="sb-status idle">IDLE</span>}</div>
          <button className="btn-sec" onClick={download} disabled={!output} style={{ marginLeft: "auto" }}>Download</button>
        </div>
        <div className="statusbar-note"><LuLock size={13} /> Client-side only. Your data never leaves your browser.</div>
      </div>
    </div>
  );
}
