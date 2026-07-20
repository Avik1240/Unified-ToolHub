import { useState } from "react";

function fmt(d: Date) {
  return {
    "Local": d.toString(),
    "UTC": d.toUTCString(),
    "ISO 8601": d.toISOString(),
    "Unix (s)": String(Math.floor(d.getTime() / 1000)),
    "Unix (ms)": String(d.getTime()),
  };
}

export function TimestampConverter() {
  const [input, setInput] = useState(String(Math.floor(Date.now() / 1000)));
  const [now, setNow] = useState(Date.now());

  const parseInput = (): Date | null => {
    const s = input.trim();
    if (/^\d+$/.test(s)) {
      const n = Number(s);
      return new Date(s.length > 10 ? n : n * 1000); // ms vs s
    }
    const d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
  };
  const d = parseInput();

  return (
    <div className="toolwrap">
      <div className="form" style={{ alignItems: "flex-end" }}>
        <label className="field"><span>Timestamp or date</span><input value={input} onChange={(e) => setInput(e.target.value)} placeholder="1700000000 or 2024-01-01T12:00:00Z" style={{ fontFamily: "var(--mono)" }} /></label>
        <button className="run" onClick={() => { const t = Date.now(); setNow(t); setInput(String(Math.floor(t / 1000))); }}>Now</button>
      </div>

      {d ? (
        <div className="result">
          <h4>Converted</h4>
          <div className="kv">
            {Object.entries(fmt(d)).map(([k, v]) => (
              <div className="kv-row" key={k}><span className="kv-k">{k}</span><span className="kv-v">{v}</span></div>
            ))}
          </div>
        </div>
      ) : <div className="banner error">Couldn't parse that. Try a Unix timestamp or an ISO date.</div>}

      <p className="hint">Current time: {new Date(now).toUTCString()} · {Math.floor(now / 1000)}</p>
    </div>
  );
}
