import { useState } from "react";
import { useToast } from "../ui/Toast";

type Tab = "base64" | "url" | "hash";

// UTF-8 safe base64
const utf8ToB64 = (s: string) => btoa(unescape(encodeURIComponent(s)));
const b64ToUtf8 = (s: string) => decodeURIComponent(escape(atob(s)));

async function sha(algo: string, text: string): Promise<string> {
  const buf = await crypto.subtle.digest(algo, new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function EncoderHash() {
  const toast = useToast();
  const [tab, setTab] = useState<Tab>("base64");
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [hashes, setHashes] = useState<{ algo: string; hex: string }[]>([]);
  const [err, setErr] = useState("");

  const run = async (op: "encode" | "decode" | "hash") => {
    setErr(""); setOutput(""); setHashes([]);
    try {
      if (tab === "base64") setOutput(op === "encode" ? utf8ToB64(input) : b64ToUtf8(input));
      else if (tab === "url") setOutput(op === "encode" ? encodeURIComponent(input) : decodeURIComponent(input));
      else if (tab === "hash") {
        const algos = ["SHA-1", "SHA-256", "SHA-384", "SHA-512"];
        setHashes(await Promise.all(algos.map(async (a) => ({ algo: a, hex: await sha(a, input) }))));
      }
    } catch (e) {
      setErr(op + " failed: " + (e instanceof Error ? e.message : String(e)));
    }
  };

  const copy = async (v: string, label = "output") => { await navigator.clipboard.writeText(v); toast(`Copied ${label}`); };

  const TABS: { id: Tab; label: string }[] = [
    { id: "base64", label: "Base64" },
    { id: "url", label: "URL encode" },
    { id: "hash", label: "Hash" },
  ];

  return (
    <div className="toolwrap">
      <div className="mode-tabs">
        {TABS.map((t) => (
          <button key={t.id} className={`mode-tab ${tab === t.id ? "active" : ""}`} onClick={() => { setTab(t.id); setOutput(""); setHashes([]); setErr(""); }}>{t.label}</button>
        ))}
      </div>

      <label className="io-lbl">Input</label>
      <textarea className="ta" style={{ minHeight: 160 }} spellCheck={false} value={input} onChange={(e) => setInput(e.target.value)} placeholder={tab === "hash" ? "Text to hash…" : "Text to convert…"} />

      <div className="toolbar">
        {tab === "hash" ? (
          <button className="run" onClick={() => run("hash")}>Compute hashes</button>
        ) : (
          <>
            <button className="run" onClick={() => run("encode")}>Encode</button>
            <button className="btn-sec" onClick={() => run("decode")}>Decode</button>
          </>
        )}
        <button className="btn-sec spacer" onClick={() => { setInput(""); setOutput(""); setHashes([]); setErr(""); }}>Clear</button>
      </div>

      {err && <div className="banner error">{err}</div>}

      {output && (
        <div className="result">
          <h4>Output <button className="btn-sec btn-xs" style={{ float: "right" }} onClick={() => copy(output)}>Copy</button></h4>
          <pre className="codeblock">{output}</pre>
        </div>
      )}

      {hashes.length > 0 && (
        <div className="result">
          <h4>Hashes</h4>
          <div className="kv">
            {hashes.map((h) => (
              <div className="kv-row" key={h.algo}>
                <span className="kv-k">{h.algo}</span>
                <span className="kv-v" onClick={() => copy(h.hex, h.algo)} style={{ cursor: "pointer" }} title="Click to copy">{h.hex}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
