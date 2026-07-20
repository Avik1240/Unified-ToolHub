import { useState } from "react";
import { useToast } from "../ui/Toast";

function b64urlDecode(s: string): string {
  s = s.replace(/-/g, "+").replace(/_/g, "/");
  while (s.length % 4) s += "=";
  const bin = atob(s);
  try {
    return decodeURIComponent(bin.split("").map((c) => "%" + c.charCodeAt(0).toString(16).padStart(2, "0")).join(""));
  } catch {
    return bin;
  }
}

const asDate = (n: number) => new Date(n * 1000).toUTCString();

export function JwtDecoder() {
  const toast = useToast();
  const [token, setToken] = useState("");
  const [decoded, setDecoded] = useState<{ header: any; payload: any; sig: string } | null>(null);
  const [err, setErr] = useState("");

  const decode = (t: string) => {
    setToken(t);
    setErr(""); setDecoded(null);
    const parts = t.trim().split(".");
    if (t.trim() === "") return;
    if (parts.length < 2) { setErr("Not a valid JWT (expected header.payload.signature)."); return; }
    try {
      const header = JSON.parse(b64urlDecode(parts[0]));
      const payload = JSON.parse(b64urlDecode(parts[1]));
      setDecoded({ header, payload, sig: parts[2] || "" });
    } catch (e) {
      setErr("Could not decode: " + (e instanceof Error ? e.message : String(e)));
    }
  };

  const copy = async (label: string, obj: any) => { await navigator.clipboard.writeText(JSON.stringify(obj, null, 2)); toast(`Copied ${label}`); };

  const p = decoded?.payload ?? {};
  const now = Math.floor(Date.now() / 1000);
  const expired = typeof p.exp === "number" && p.exp < now;

  return (
    <div className="toolwrap">
      <label className="io-lbl">JWT</label>
      <textarea className="ta" style={{ minHeight: 130 }} placeholder="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9…" spellCheck={false} value={token} onChange={(e) => decode(e.target.value)} />
      <p className="hint">Decoded locally in your browser. The signature is <strong>not</strong> verified (that needs the secret/key).</p>

      {err && <div className="banner error">{err}</div>}

      {decoded && (
        <>
          <div className="result">
            <h4>Header <button className="btn-sec btn-xs" style={{ float: "right" }} onClick={() => copy("header", decoded.header)}>Copy</button></h4>
            <pre className="codeblock">{JSON.stringify(decoded.header, null, 2)}</pre>
          </div>
          <div className="result">
            <h4>Payload <button className="btn-sec btn-xs" style={{ float: "right" }} onClick={() => copy("payload", decoded.payload)}>Copy</button></h4>
            <pre className="codeblock">{JSON.stringify(decoded.payload, null, 2)}</pre>
            <div className="kv" style={{ marginTop: 12 }}>
              {typeof p.iat === "number" && <div className="kv-row"><span className="kv-k">issued at</span><span className="kv-v">{asDate(p.iat)}</span></div>}
              {typeof p.nbf === "number" && <div className="kv-row"><span className="kv-k">not before</span><span className="kv-v">{asDate(p.nbf)}</span></div>}
              {typeof p.exp === "number" && <div className="kv-row"><span className="kv-k">expires</span><span className={`kv-v ${expired ? "pill-err" : "pill-ok"}`}>{asDate(p.exp)} {expired ? "· EXPIRED" : "· valid"}</span></div>}
              {decoded.header?.alg && <div className="kv-row"><span className="kv-k">algorithm</span><span className="kv-v">{decoded.header.alg}</span></div>}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
