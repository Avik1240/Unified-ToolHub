import { useEffect, useMemo, useRef, useState } from "react";
import { LuSearch, LuCornerDownLeft, LuHistory } from "react-icons/lu";
import { usePlatform } from "../platform";
import { getRecents } from "./recents";

const slug = (s: string) => "cat-" + s.toLowerCase().replace(/[^a-z]/g, "");

export function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { tools, getTool } = usePlatform();
  const [q, setQ] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  const results = useMemo(() => {
    const s = q.trim().toLowerCase();
    if (!s) return tools;
    return tools.filter((t) => (t.name + " " + t.tagline + " " + t.category + " " + t.capabilities.join(" ")).toLowerCase().includes(s));
  }, [q, tools]);
  const recents = useMemo(() => (open && !q ? getRecents().map(getTool).filter(Boolean) : []), [open, q, getTool]);

  useEffect(() => { if (open) { setQ(""); setActive(0); setTimeout(() => inputRef.current?.focus(), 40); } }, [open]);
  useEffect(() => setActive(0), [q]);

  const go = (id: string) => { window.location.hash = `#/tool/${id}`; onClose(); };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, results.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    else if (e.key === "Enter" && results[active]) { go(results[active].id); }
    else if (e.key === "Escape") { onClose(); }
  };

  if (!open) return null;
  return (
    <div className="cmdk-backdrop" onClick={onClose}>
      <div className="cmdk" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Search tools">
        <div className="cmdk-search">
          <LuSearch size={17} className="cmdk-icon" />
          <input ref={inputRef} placeholder="Search tools…" value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={onKey} />
          <kbd className="cmdk-esc">esc</kbd>
        </div>
        <div className="cmdk-list">
          <div className="cmdk-sec">{q ? "Results" : "Recommended tools"}</div>
          {results.length === 0 && <div className="cmdk-empty">No tools match “{q}”.</div>}
          {results.map((t, i) => {
            const Icon = t.icon;
            return (
              <button key={t.id} className={`cmdk-item ${i === active ? "active" : ""}`} onMouseEnter={() => setActive(i)} onClick={() => go(t.id)}>
                <span className="cmdk-item-icon"><Icon size={19} /></span>
                <span className="cmdk-item-text">
                  <span className="cmdk-item-name">{t.name}</span>
                  <span className="cmdk-item-desc">{t.tagline}</span>
                </span>
                <span className={`cmdk-cat ${slug(t.category)}`}>{t.category}</span>
                {i === active && <LuCornerDownLeft size={15} className="cmdk-enter" />}
              </button>
            );
          })}
          {recents.length > 0 && (
            <>
              <div className="cmdk-sec">Recents</div>
              {recents.map((t: any) => (
                <button key={"r-" + t.id} className="cmdk-item recent" onClick={() => go(t.id)}>
                  <span className="cmdk-recent-icon"><LuHistory size={16} /></span>
                  <span className="cmdk-item-text"><span className="cmdk-item-name">{t.name}</span></span>
                </button>
              ))}
            </>
          )}
        </div>
        <div className="cmdk-foot">
          <span><kbd>↑</kbd><kbd>↓</kbd> navigate</span>
          <span><kbd>↵</kbd> open</span>
          <span><kbd>esc</kbd> close</span>
        </div>
      </div>
    </div>
  );
}
