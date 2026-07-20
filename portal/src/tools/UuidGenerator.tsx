import { useState } from "react";
import { useToast } from "../ui/Toast";

const uuid = () =>
  (crypto as any).randomUUID
    ? crypto.randomUUID()
    : "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
        const r = (Math.random() * 16) | 0;
        return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
      });

export function UuidGenerator() {
  const toast = useToast();
  const [count, setCount] = useState(5);
  const [list, setList] = useState<string[]>(() => Array.from({ length: 5 }, uuid));

  const gen = () => setList(Array.from({ length: Math.max(1, Math.min(100, count)) }, uuid));
  const copyOne = async (v: string) => { await navigator.clipboard.writeText(v); toast("Copied UUID"); };
  const copyAll = async () => { await navigator.clipboard.writeText(list.join("\n")); toast(`Copied ${list.length} UUIDs`); };

  return (
    <div className="toolwrap">
      <div className="form" style={{ alignItems: "flex-end" }}>
        <label className="field small"><span>How many</span><input type="number" min={1} max={100} value={count} onChange={(e) => setCount(Number(e.target.value))} /></label>
        <button className="run" onClick={gen}>Generate</button>
        <button className="btn-sec" onClick={copyAll}>Copy all</button>
      </div>
      <div className="result">
        <h4>UUID v4</h4>
        <div className="kv">
          {list.map((u, i) => (
            <div className="kv-row" key={i}>
              <span className="kv-v" style={{ cursor: "pointer" }} onClick={() => copyOne(u)} title="Click to copy">{u}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
