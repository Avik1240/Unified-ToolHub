import { useEffect, useRef, useState } from "react";
import QRCode from "qrcode";
import { useToast } from "../ui/Toast";

export function QrGenerator() {
  const toast = useToast();
  const [text, setText] = useState("https://example.com");
  const [size, setSize] = useState(256);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    if (!canvasRef.current) return;
    if (!text) { const c = canvasRef.current.getContext("2d"); c?.clearRect(0, 0, size, size); return; }
    QRCode.toCanvas(canvasRef.current, text, { width: size, margin: 1, color: { dark: "#0b0b0f", light: "#ffffff" } }, () => {});
  }, [text, size]);

  const download = () => {
    const url = canvasRef.current?.toDataURL("image/png");
    if (!url) return;
    const a = document.createElement("a"); a.href = url; a.download = "qr.png"; a.click();
    toast("Downloaded QR code");
  };

  return (
    <div className="toolwrap">
      <label className="io-lbl">Text or URL</label>
      <textarea className="ta" style={{ minHeight: 110 }} value={text} onChange={(e) => setText(e.target.value)} placeholder="Anything: a URL, Wi-Fi string, text…" />
      <div className="form" style={{ alignItems: "flex-end", marginTop: 16 }}>
        <label className="field small"><span>Size (px)</span>
          <select value={size} onChange={(e) => setSize(Number(e.target.value))}>
            <option value={128}>128</option><option value={256}>256</option><option value={384}>384</option><option value={512}>512</option>
          </select></label>
        <button className="run" onClick={download} disabled={!text}>Download PNG</button>
      </div>
      <div className="result" style={{ textAlign: "center" }}>
        <h4>Preview</h4>
        <div className="qr-wrap"><canvas ref={canvasRef} /></div>
      </div>
    </div>
  );
}
