import { useMemo, useState } from "react";

export function RegexTester() {
  const [pattern, setPattern] = useState("\\b\\w+@\\w+\\.\\w+\\b");
  const [flags, setFlags] = useState("g");
  const [text, setText] = useState("Contact a@b.com or c@d.org for details.");

  const { error, matches, parts } = useMemo(() => {
    try {
      const re = new RegExp(pattern, flags.includes("g") ? flags : flags + "g");
      const ms = [...text.matchAll(re)];
      const parts: { s: string; hit: boolean }[] = [];
      let last = 0;
      for (const m of ms) {
        const i = m.index ?? 0;
        if (i > last) parts.push({ s: text.slice(last, i), hit: false });
        parts.push({ s: m[0], hit: true });
        last = i + m[0].length;
      }
      if (last < text.length) parts.push({ s: text.slice(last), hit: false });
      return { error: "", matches: ms, parts };
    } catch (e) {
      return { error: e instanceof Error ? e.message : String(e), matches: [], parts: [{ s: text, hit: false }] };
    }
  }, [pattern, flags, text]);

  return (
    <div className="toolwrap">
      <div className="form" style={{ alignItems: "flex-end" }}>
        <label className="field"><span>Pattern</span><input value={pattern} onChange={(e) => setPattern(e.target.value)} style={{ fontFamily: "var(--mono)" }} /></label>
        <label className="field small"><span>Flags</span><input value={flags} onChange={(e) => setFlags(e.target.value)} style={{ fontFamily: "var(--mono)" }} /></label>
      </div>
      {error && <div className="banner error">{error}</div>}
      <label className="io-lbl" style={{ marginTop: 16, display: "block" }}>Test string</label>
      <textarea className="ta" style={{ minHeight: 130 }} value={text} onChange={(e) => setText(e.target.value)} spellCheck={false} />
      <div className="result">
        <h4>{matches.length} match{matches.length !== 1 ? "es" : ""}</h4>
        <pre className="codeblock">{parts.map((p, i) => p.hit ? <mark key={i} className="rx-hit">{p.s}</mark> : <span key={i}>{p.s}</span>)}</pre>
        {matches.length > 0 && (
          <div className="kv" style={{ marginTop: 12 }}>
            {matches.slice(0, 50).map((m, i) => (
              <div className="kv-row" key={i}>
                <span className="kv-k">#{i + 1} @ {m.index}</span>
                <span className="kv-v">{m[0]}{m.length > 1 ? "  ·  groups: " + m.slice(1).join(", ") : ""}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
