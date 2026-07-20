import { useEffect, useRef, useState } from "react";
import { useToast } from "../ui/Toast";

type Status = "pending" | "converting" | "done" | "error";
interface Item {
  id: number;
  file: File;
  name: string;
  originalSize: number;
  previewUrl: string;
  webpBlob: Blob | null;
  webpSize: number;
  status: Status;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(2) + " MB";
}

// Core conversion — canvas.toBlob to image/webp, ported 1:1.
function fileToWebP(file: File, quality: number): Promise<Blob> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = img.naturalWidth;
      canvas.height = img.naturalHeight;
      const ctx = canvas.getContext("2d");
      if (!ctx) { URL.revokeObjectURL(url); reject(new Error("No canvas ctx")); return; }
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0);
      URL.revokeObjectURL(url);
      canvas.toBlob(
        (blob) => (blob ? resolve(blob) : reject(new Error("Conversion failed"))),
        "image/webp",
        quality
      );
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("Load failed")); };
    img.src = url;
  });
}

function loadJSZip(): Promise<any> {
  return new Promise((res, rej) => {
    if ((window as any).JSZip) return res((window as any).JSZip);
    const s = document.createElement("script");
    s.src = "https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js";
    s.onload = () => res((window as any).JSZip);
    s.onerror = rej;
    document.head.appendChild(s);
  });
}

export function WebpConverter() {
  const [items, setItems] = useState<Item[]>([]);
  const [quality, setQuality] = useState(85);
  const [dragOver, setDragOver] = useState(false);
  const [progress, setProgress] = useState<{ show: boolean; pct: number; info: string }>({
    show: false, pct: 0, info: "",
  });
  const toast = useToast();
  const nextId = useRef(0);
  const itemsRef = useRef<Item[]>(items);
  itemsRef.current = items;
  const qualityRef = useRef(quality);
  qualityRef.current = quality;

  useEffect(() => {
    return () => itemsRef.current.forEach((it) => URL.revokeObjectURL(it.previewUrl));
  }, []);

  const addFiles = (files: File[]) => {
    const imgs = files.filter((f) => f.type.startsWith("image/"));
    const added = imgs.map((file) => ({
      id: nextId.current++,
      file,
      name: file.name,
      originalSize: file.size,
      previewUrl: URL.createObjectURL(file),
      webpBlob: null,
      webpSize: 0,
      status: "pending" as Status,
    }));
    setItems((prev) => [...prev, ...added]);
  };

  const setStatus = (id: number, patch: Partial<Item>) =>
    setItems((prev) => prev.map((it) => (it.id === id ? { ...it, ...patch } : it)));

  const convertOne = async (id: number) => {
    const item = itemsRef.current.find((i) => i.id === id);
    if (!item || item.status === "converting") return;
    setStatus(id, { status: "converting" });
    try {
      const blob = await fileToWebP(item.file, qualityRef.current / 100);
      setStatus(id, { status: "done", webpBlob: blob, webpSize: blob.size });
    } catch {
      setStatus(id, { status: "error" });
      toast(`Could not convert ${item.name}`, "error");
    }
  };

  const convertAll = async () => {
    const pending = itemsRef.current.filter((i) => i.status !== "done" && i.status !== "converting");
    if (!pending.length) return;
    setProgress({ show: true, pct: 0, info: "" });
    let done = 0;
    for (const it of pending) {
      await convertOne(it.id);
      done++;
      setProgress({ show: true, pct: Math.round((done / pending.length) * 100), info: `${done} / ${pending.length} converted` });
    }
    setTimeout(() => setProgress({ show: false, pct: 100, info: `All ${done} images converted` }), 800);
    toast(`Converted ${done} image${done !== 1 ? "s" : ""} to WebP`);
  };

  const downloadOne = (id: number) => {
    const item = itemsRef.current.find((i) => i.id === id);
    if (!item || !item.webpBlob) return;
    const url = URL.createObjectURL(item.webpBlob);
    const a = document.createElement("a");
    a.href = url;
    a.download = item.name.replace(/\.[^.]+$/, "") + ".webp";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const downloadAll = async () => {
    const done = itemsRef.current.filter((i) => i.status === "done" && i.webpBlob);
    if (!done.length) return;
    if (done.length === 1) { downloadOne(done[0].id); return; }
    try {
      const JSZip = await loadJSZip();
      const zip = new JSZip();
      done.forEach((it) => zip.file(it.name.replace(/\.[^.]+$/, "") + ".webp", it.webpBlob!));
      const zipBlob = await zip.generateAsync({ type: "blob" });
      const url = URL.createObjectURL(zipBlob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "webp-images.zip";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    } catch {
      for (const it of done) { downloadOne(it.id); await new Promise((r) => setTimeout(r, 300)); }
    }
  };

  const removeItem = (id: number) => {
    const it = itemsRef.current.find((i) => i.id === id);
    if (it) URL.revokeObjectURL(it.previewUrl);
    setItems((prev) => prev.filter((i) => i.id !== id));
  };

  const clearAll = () => {
    itemsRef.current.forEach((it) => URL.revokeObjectURL(it.previewUrl));
    setItems([]);
    setProgress({ show: false, pct: 0, info: "" });
  };

  const doneCount = items.filter((i) => i.status === "done").length;
  const badgeText: Record<Status, string> = {
    pending: "Pending", converting: "Converting…", done: "Ready ✓", error: "Error",
  };

  return (
    <div className="wc">
      <div
        className={`wc-drop ${dragOver ? "over" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => { e.preventDefault(); setDragOver(false); addFiles([...e.dataTransfer.files]); }}
      >
        <input
          type="file"
          accept="image/*"
          multiple
          onChange={(e) => { addFiles([...(e.target.files ?? [])]); e.currentTarget.value = ""; }}
        />
        <div className="wc-drop-icon">⬆</div>
        <h2>Drop images here or click to browse</h2>
        <p>Supports <span>JPG, PNG, GIF, BMP, TIFF, AVIF, HEIC</span> and other image formats</p>
      </div>

      <div className="wc-controls">
        <label>Quality: <strong>{quality}</strong>%</label>
        <input type="range" min={1} max={100} value={quality} onChange={(e) => setQuality(Number(e.target.value))} />
        <button className="run" onClick={convertAll} disabled={items.length === 0}>Convert All</button>
        <button className="run" onClick={downloadAll} disabled={doneCount === 0}>Download All</button>
        <button className="btn-sec" style={{ marginLeft: "auto" }} onClick={clearAll}>Clear All</button>
      </div>

      {items.length > 0 && (
        <div>
          <div className="wc-toolbar">
            <span className="wc-count">{items.length} file{items.length !== 1 ? "s" : ""}</span>
            <span className="wc-progress-info">{progress.info}</span>
          </div>
          {progress.show && (
            <div className="wc-progress"><div className="wc-progress-fill" style={{ width: progress.pct + "%" }} /></div>
          )}
          <div className="wc-grid">
            {items.map((it) => {
              const ext = it.name.split(".").pop()?.toUpperCase() ?? "";
              const short = it.name.length > 22 ? it.name.slice(0, 19) + "…" : it.name;
              return (
                <div className="wc-card" key={it.id}>
                  <img className="wc-thumb" src={it.previewUrl} alt={it.name} />
                  <div className="wc-card-body">
                    <div className="wc-name" title={it.name}>{short}</div>
                    <div className="wc-meta">
                      <span>{ext}</span>
                      <span>{formatBytes(it.originalSize)}</span>
                      {it.status === "done" && <span className="after">→ {formatBytes(it.webpSize)}</span>}
                    </div>
                    <div style={{ marginBottom: 8 }}>
                      <span className={`wc-badge ${it.status}`}>{badgeText[it.status]}</span>
                    </div>
                    <div className="wc-actions">
                      <button className="btn-sec btn-xs" onClick={() => convertOne(it.id)} disabled={it.status === "converting"}>
                        {it.status === "done" ? "Re-convert" : "Convert"}
                      </button>
                      <button className="run btn-xs" onClick={() => downloadOne(it.id)} disabled={it.status !== "done"}>Download</button>
                      <button className="btn-danger btn-xs" onClick={() => removeItem(it.id)}>✕</button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
