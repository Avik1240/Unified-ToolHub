import { useEffect, useState } from "react";
import { LuHexagon, LuSearch, LuMenu, LuArrowLeft, LuGithub, LuGlobe, LuShare2, LuHeart } from "react-icons/lu";
import { usePlatform } from "./platform";
import { ToolDef } from "./tools/types";
import { Home } from "./Home";
import { CommandPalette } from "./ui/CommandPalette";
import { pushRecent } from "./ui/recents";

const IS_MAC = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform);
const SHORTCUT = IS_MAC ? "⌘K" : "Ctrl K";

export const scrollTo = (id: string) => (e: React.MouseEvent) => {
  e.preventDefault();
  document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
};

function useHashRoute() {
  const [route, setRoute] = useState(window.location.hash.slice(1) || "/");
  useEffect(() => {
    const f = () => { setRoute(window.location.hash.slice(1) || "/"); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  return route;
}

function ToolContainer({ tool }: { tool: ToolDef }) {
  const Body = tool.component;
  const Icon = tool.icon;
  useEffect(() => { pushRecent(tool.id); }, [tool.id]);
  return (
    <div className="tool-page">
      <div className="tool-hero">
        <div className="tool-hero-icon"><Icon size={27} /></div>
        <div className="tool-hero-text">
          <div className="tool-hero-top">
            <h1>{tool.name}</h1>
            <span className={`tag ${tool.kind}`}>{tool.kind}</span>
            <span className="tag cat">{tool.category}</span>
          </div>
          <p>{tool.tagline}</p>
        </div>
      </div>
      <Body />
    </div>
  );
}

function SiteFooter({ tools }: { tools: ToolDef[] }) {
  const link = (id: string) => {
    const t = tools.find((x) => x.id === id);
    return t ? <a key={id} href={`#/tool/${id}`}>{t.name}</a> : null;
  };
  return (
    <footer className="site-foot">
      <div className="foot-cols">
        <div className="foot-brand">
          <a className="brand" href="#/"><span className="brand-mark"><LuHexagon size={15} /></span> Unified ToolHub</a>
          <p>The internal developer toolbox. Fast, private, and always growing — runs on your own network.</p>
          <div className="foot-social">
            <span className="fs-btn" title="Repository"><LuGithub size={16} /></span>
            <span className="fs-btn" title="Network"><LuGlobe size={16} /></span>
            <span className="fs-btn" title="Share"><LuShare2 size={16} /></span>
          </div>
        </div>
        <div className="foot-col">
          <h5>Data &amp; code</h5>
          {["json-formatter", "jwt-decoder", "encoder-hash", "regex-tester"].map(link)}
        </div>
        <div className="foot-col">
          <h5>Dev utilities</h5>
          {["diff-viewer", "uuid-generator", "timestamp-converter", "color-studio"].map(link)}
        </div>
        <div className="foot-col">
          <h5>Media &amp; web</h5>
          {["webp-converter", "qr-generator", "css-minifier", "html-validation-checker"].map(link)}
        </div>
      </div>
      <div className="foot-bar">
        <span>© 2026 Unified ToolHub · internal build v1</span>
        <span className="foot-status"><i className="dot-live" /> All systems operational</span>
        <span className="foot-heart">Built with <LuHeart size={12} /> for the team</span>
      </div>
    </footer>
  );
}

export function App() {
  const route = useHashRoute();
  const { tools, getTool } = usePlatform();
  const [paletteOpen, setPaletteOpen] = useState(false);

  const isHome = route === "/" || route === "";
  const activeTool = route.startsWith("/tool/") ? getTool(route.split("/")[2]) : undefined;

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setPaletteOpen((o) => !o); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className="app">
      <header className="topbar">
        <a className="brand" href="#/">
          <span className="brand-mark"><LuHexagon size={15} /></span> Unified ToolHub
        </a>
        {isHome && (
          <nav className="topnav only-desktop">
            <a href="#tools" onClick={scrollTo("tools")}>Tools</a>
            <a href="#services" onClick={scrollTo("services")}>Why</a>
            <a href="#how" onClick={scrollTo("how")}>How it works</a>
          </nav>
        )}
        {!isHome && (
          <nav className="crumbs only-desktop">
            <a href="#/"><LuArrowLeft size={14} style={{ verticalAlign: "-2px" }} /> All tools</a>
            <span className="crumb-title">{activeTool?.name ?? "Not found"}</span>
          </nav>
        )}
        <div className="topbar-right">
          <button className="search-pill" onClick={() => setPaletteOpen(true)} aria-label="Search tools">
            <LuSearch size={16} className="search-pill-icon" />
            <span className="search-pill-text">Search tools</span>
            <kbd>{SHORTCUT}</kbd>
          </button>
          <button className="hamburger only-mobile" onClick={() => setPaletteOpen(true)} aria-label="Open menu">
            <LuMenu size={20} />
          </button>
        </div>
      </header>

      <main className={isHome ? "content home-content" : "content"}>
        {isHome ? (
          <Home tools={tools} />
        ) : activeTool ? (
          <ToolContainer tool={activeTool} />
        ) : (
          <div className="banner error">Unknown tool. <a href="#/">Back to all tools</a></div>
        )}
      </main>

      <SiteFooter tools={tools} />
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
    </div>
  );
}
