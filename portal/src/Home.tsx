import { useEffect, useRef, useState } from "react";
import { LuShieldCheck, LuZap, LuComponent, LuArrowRight } from "react-icons/lu";
import { ToolDef } from "./tools/types";
import { scrollTo } from "./App";

function CountUp({ value }: { value: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const el = ref.current; if (!el) return;
    let raf = 0;
    const animate = () => {
      const t0 = performance.now();
      const step = (t: number) => {
        const p = Math.min(1, (t - t0) / 1100);
        el.textContent = String(Math.round(value * (1 - Math.pow(1 - p, 3))));
        if (p < 1) raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    };
    const io = new IntersectionObserver((e) => { if (e[0].isIntersecting) { animate(); io.disconnect(); } }, { threshold: 0.5 });
    io.observe(el);
    return () => { cancelAnimationFrame(raf); io.disconnect(); };
  }, [value]);
  return <span ref={ref}>0</span>;
}

function ToolCard({ tool }: { tool: ToolDef }) {
  const Icon = tool.icon;
  return (
    <a className="card" href={`#/tool/${tool.id}`}>
      <div className="card-glow" aria-hidden="true" />
      {tool.soon && <span className="card-badge">SOON</span>}
      <div className="card-icon"><Icon size={22} /></div>
      <h3>{tool.name}</h3>
      <p className="card-desc">{tool.tagline}</p>
      <div className="card-foot">
        <span className={`tag ${tool.kind}`}>{tool.kind === "instant" ? "Instant" : "Job-based"}</span>
        <LuArrowRight size={17} className="card-arrow" />
      </div>
    </a>
  );
}

type Filter = "all" | "instant" | "job";

export function Home({ tools }: { tools: ToolDef[] }) {
  const [filter, setFilter] = useState<Filter>("all");
  const instant = tools.filter((t) => t.kind === "instant").length;
  const jobs = tools.filter((t) => t.kind === "job").length;
  const shown = filter === "all" ? tools : tools.filter((t) => t.kind === filter);

  useEffect(() => {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    document.querySelectorAll("[data-reveal]").forEach((el) => io.observe(el));
    let raf = 0;
    const onScroll = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const y = window.scrollY;
        document.querySelectorAll<HTMLElement>("[data-speed]").forEach((el) => {
          el.style.transform = `translate3d(0, ${(y * parseFloat(el.dataset.speed || "0")).toFixed(1)}px, 0)`;
        });
        const bar = document.getElementById("scrollbar");
        if (bar) { const h = document.documentElement.scrollHeight - window.innerHeight; bar.style.width = `${h > 0 ? Math.min(100, (y / h) * 100) : 0}%`; }
      });
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => { io.disconnect(); window.removeEventListener("scroll", onScroll); cancelAnimationFrame(raf); };
  }, [tools.length]);

  const STATS = [
    { label: "Tools integrated", value: <CountUp value={tools.length} />, tone: "v" },
    { label: "Instant tools", value: <CountUp value={instant} />, tone: "g" },
    { label: "Job-based", value: <CountUp value={jobs} />, tone: "c" },
    { label: "Runs locally", value: "100%", tone: "v" },
  ];
  const FEATURES = [
    { icon: LuZap, title: "Zero latency", body: "Instant tools run entirely on the client — sub-millisecond response for your sensitive data." },
    { icon: LuShieldCheck, title: "Private by design", body: "Nothing you paste or upload leaves your browser. No accounts, no logging, no tracking." },
    { icon: LuComponent, title: "Component architecture", body: `Every tool is a component in one hub — ${tools.length} today, and adding more is a one-line change.` },
  ];
  const STEPS = [
    ["01", "Pick a tool", "Browse the library or hit search to find exactly what you need."],
    ["02", "Run it", "Use it in-browser, or submit a job with your inputs and watch the live log."],
    ["03", "Get results", "Copy, download, or export the output when it's ready. That's it."],
  ];

  return (
    <div className="landing">
      <div id="scrollbar" className="scroll-progress" aria-hidden="true" />

      <section className="hero">
        <div className="hero-orb orb-a" data-speed="0.25" aria-hidden="true" />
        <div className="hero-orb orb-b" data-speed="0.45" aria-hidden="true" />
        <div className="hero-grid" aria-hidden="true" />
        <div className="hero-inner">
          <span className="eyebrow reveal" data-reveal>Internal toolbox</span>
          <h1 className="reveal" data-reveal style={{ transitionDelay: "70ms" }}>
            Every team tool,<br /><span className="grad">one place to run it.</span>
          </h1>
          <p className="lede reveal" data-reveal style={{ transitionDelay: "140ms" }}>
            One platform, one theme, every tool as a component. Open browser-based utilities
            instantly, or kick off longer jobs and download the results — no install, no login.
          </p>
          <div className="hero-cta reveal" data-reveal style={{ transitionDelay: "210ms" }}>
            <a className="btn primary" href="#tools" onClick={scrollTo("tools")}>Browse tools</a>
            <a className="btn ghost" href="#how" onClick={scrollTo("how")}>How it works</a>
          </div>
          <div className="stats reveal" data-reveal style={{ transitionDelay: "280ms" }}>
            {STATS.map((s) => (
              <div className="stat" key={s.label}>
                <span className="stat-label">{s.label}</span>
                <strong className={`stat-val tone-${s.tone}`}>{s.value}</strong>
              </div>
            ))}
          </div>
        </div>
        <div className="scroll-cue" aria-hidden="true"><span /></div>
      </section>

      <section id="tools" className="section">
        <div className="section-head reveal" data-reveal>
          <h2>Available tools</h2>
          <p>Instant utilities for strings, files, and data — plus longer-running jobs.</p>
        </div>
        <div className="filters reveal" data-reveal>
          <button className={`chip ${filter === "all" ? "active" : ""}`} onClick={() => setFilter("all")}>All <span>{tools.length}</span></button>
          <button className={`chip ${filter === "instant" ? "active" : ""}`} onClick={() => setFilter("instant")}>Instant <span>{instant}</span></button>
          <button className={`chip ${filter === "job" ? "active" : ""}`} onClick={() => setFilter("job")}>Jobs <span>{jobs}</span></button>
        </div>
        <div className="grid">{shown.map((t) => <ToolCard key={t.id} tool={t} />)}</div>
      </section>

      <section id="services" className="section band">
        <div className="section-head center reveal" data-reveal>
          <h2>Why developers choose ToolHub</h2>
          <p>Engineered for performance, privacy, and a clean component architecture.</p>
        </div>
        <div className="features">
          {FEATURES.map((f, i) => {
            const Icon = f.icon;
            return (
              <div className="feature center reveal" data-reveal key={f.title} style={{ transitionDelay: `${i * 100}ms` }}>
                <div className="feature-icon"><Icon size={22} /></div>
                <h3>{f.title}</h3>
                <p>{f.body}</p>
              </div>
            );
          })}
        </div>
      </section>

      <section id="how" className="section">
        <div className="gs-grid">
          <div className="gs-steps">
            <div className="section-head reveal" data-reveal><h2>Getting started in seconds</h2><p>Three steps, every tool.</p></div>
            <div className="steprows">
              {STEPS.map(([no, h, p], i) => (
                <div className="steprow reveal" data-reveal key={no} style={{ transitionDelay: `${i * 90}ms` }}>
                  <span className="steprow-no">{no}</span>
                  <div className="steprow-text"><h4>{h}</h4><p>{p}</p></div>
                </div>
              ))}
            </div>
          </div>
          <div className="terminal reveal" data-reveal style={{ transitionDelay: "120ms" }}>
            <div className="terminal-bar"><i /><i /><i /><span className="terminal-title">unified-toolhub — bash</span></div>
            <pre className="terminal-body">{`$ docker compose up
[+] Running 2/2
 `}<span className="t-ok">✓</span>{` Container toolhub-app     Started
 `}<span className="t-ok">✓</span>{` Container toolhub-caddy   Started

portal + `}<span className="t-hi">13 tools</span>{` + job API ready
→ open `}<span className="t-link">http://localhost:8080</span>{`
$ `}<span className="t-caret" /></pre>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="cta reveal" data-reveal>
          <h2>Ready to dive in?</h2>
          <p>No login, no tracking — just open a tool and go. It runs on your own network.</p>
          <a className="btn primary" href="#tools" onClick={scrollTo("tools")}>Browse all tools</a>
          <span className="cta-note">No account required · runs locally</span>
        </div>
      </section>
    </div>
  );
}
