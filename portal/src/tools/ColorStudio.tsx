import { useState } from "react";
import { useToast } from "../ui/Toast";

function parse(input: string): [number, number, number] | null {
  const s = input.trim();
  let m = s.match(/^#?([0-9a-f]{3}|[0-9a-f]{6})$/i);
  if (m) {
    let h = m[1];
    if (h.length === 3) h = h.split("").map((c) => c + c).join("");
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  m = s.match(/rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/i);
  if (m) return [+m[1], +m[2], +m[3]];
  return null;
}
const toHex = (r: number, g: number, b: number) => "#" + [r, g, b].map((x) => x.toString(16).padStart(2, "0")).join("");
function toHsl(r: number, g: number, b: number) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  let h = 0, s = 0; const l = (max + min) / 2;
  if (max !== min) {
    const d = max - min;
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    if (max === r) h = (g - b) / d + (g < b ? 6 : 0);
    else if (max === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    h /= 6;
  }
  return [Math.round(h * 360), Math.round(s * 100), Math.round(l * 100)];
}
const lum = (r: number, g: number, b: number) => {
  const a = [r, g, b].map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
  return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2];
};
const contrast = (c1: [number, number, number], c2: [number, number, number]) => {
  const l1 = lum(...c1), l2 = lum(...c2);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
};

export function ColorStudio() {
  const toast = useToast();
  const [fg, setFg] = useState("#7c6cff");
  const [bg, setBg] = useState("#0d0d12");
  const cf = parse(fg), cb = parse(bg);
  const ratio = cf && cb ? contrast(cf, cb) : null;
  const copy = async (v: string) => { await navigator.clipboard.writeText(v); toast(`Copied ${v}`); };
  const grade = (r: number) => r >= 7 ? "AAA" : r >= 4.5 ? "AA" : r >= 3 ? "AA large" : "Fail";

  return (
    <div className="toolwrap">
      <div className="io2">
        <div className="io-col"><label className="io-lbl">Foreground</label>
          <div className="color-row"><input className="color-swatch" type="color" value={cf ? toHex(...cf) : "#000000"} onChange={(e) => setFg(e.target.value)} />
          <input className="color-text" value={fg} onChange={(e) => setFg(e.target.value)} /></div></div>
        <div className="io-col"><label className="io-lbl">Background</label>
          <div className="color-row"><input className="color-swatch" type="color" value={cb ? toHex(...cb) : "#000000"} onChange={(e) => setBg(e.target.value)} />
          <input className="color-text" value={bg} onChange={(e) => setBg(e.target.value)} /></div></div>
      </div>

      {cf && (
        <div className="result">
          <h4>Foreground conversions</h4>
          <div className="kv">
            <div className="kv-row"><span className="kv-k">HEX</span><span className="kv-v" style={{ cursor: "pointer" }} onClick={() => copy(toHex(...cf))}>{toHex(...cf)}</span></div>
            <div className="kv-row"><span className="kv-k">RGB</span><span className="kv-v" style={{ cursor: "pointer" }} onClick={() => copy(`rgb(${cf.join(", ")})`)}>rgb({cf.join(", ")})</span></div>
            <div className="kv-row"><span className="kv-k">HSL</span><span className="kv-v">hsl({toHsl(...cf).map((x, i) => i ? x + "%" : x).join(", ")})</span></div>
          </div>
        </div>
      )}

      <div className="result" style={{ background: cb ? toHex(...cb) : undefined }}>
        <h4 style={{ color: cf ? toHex(...cf) : undefined }}>Contrast preview</h4>
        <p style={{ color: cf ? toHex(...cf) : undefined, fontSize: 18, margin: "6px 0" }}>The quick brown fox jumps over the lazy dog.</p>
        {ratio != null ? (
          <div style={{ color: cf ? toHex(...cf) : undefined, fontSize: 14 }}>
            Ratio <strong>{ratio.toFixed(2)}:1</strong> · <strong>{grade(ratio)}</strong>
          </div>
        ) : <div className="pill-err">Enter valid colors (hex or rgb).</div>}
      </div>
    </div>
  );
}
