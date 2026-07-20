import { useState } from "react";
import { api } from "../api";
import { JobPanel } from "./JobPanel";

type Mode = "validate_xlsx" | "site_crawl" | "broken_links" | "compliance";

const MODES: { id: Mode; label: string; desc: string; upload: boolean }[] = [
  { id: "validate_xlsx", label: "Validate URLs in Excel", upload: true,
    desc: "W3C-validate every URL in an .xlsx and write a STATUS column." },
  { id: "site_crawl", label: "Crawl + validate a site", upload: false,
    desc: "Crawl a whole site and validate each page's HTML." },
  { id: "broken_links", label: "Find broken links", upload: false,
    desc: "Crawl a site and report broken/dead links." },
  { id: "compliance", label: "Compliance audit", upload: false,
    desc: "Crawl a site and run an accessibility/compliance audit." },
];

export function HtmlValidationView() {
  const [mode, setMode] = useState<Mode>("validate_xlsx");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [maxPages, setMaxPages] = useState(200);
  const [jobId, setJobId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const active = MODES.find((m) => m.id === mode)!;

  const run = async () => {
    setErr("");
    setBusy(true);
    try {
      const fd = new FormData();
      if (active.upload) {
        if (!file) throw new Error("Choose an .xlsx file first.");
        fd.append("file", file);
      } else {
        if (!url) throw new Error("Enter a site URL first.");
        fd.append("root_url", url);
        fd.append("max_pages", String(maxPages));
      }
      const job = await api.post(`/api/html-validation/${mode}`, fd);
      setJobId(job.id);
    } catch (e) {
      setErr(String(e instanceof Error ? e.message : e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="tool-view">
      <div className="mode-tabs">
        {MODES.map((m) => (
          <button
            key={m.id}
            className={`mode-tab ${m.id === mode ? "active" : ""}`}
            onClick={() => {
              setMode(m.id);
              setJobId(null);
            }}
          >
            {m.label}
          </button>
        ))}
      </div>

      <p className="muted desc">{active.desc}</p>

      <div className="form">
        {active.upload ? (
          <label className="field">
            <span>Excel file (.xlsx)</span>
            <input
              type="file"
              accept=".xlsx"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
        ) : (
          <>
            <label className="field">
              <span>Site URL</span>
              <input
                type="url"
                placeholder="https://example.com/"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
              />
            </label>
            <label className="field small">
              <span>Max pages</span>
              <input
                type="number"
                value={maxPages}
                min={1}
                onChange={(e) => setMaxPages(Number(e.target.value))}
              />
            </label>
          </>
        )}
        <button className="run" onClick={run} disabled={busy}>
          {busy ? "Starting…" : "Run"}
        </button>
      </div>

      {err && <div className="banner error">{err}</div>}
      <p className="muted hint">
        Note: this tool needs outbound network access (validator.nu + the target
        site). It runs sequentially and can be resumed if interrupted.
      </p>

      {jobId && <JobPanel jobId={jobId} />}
    </div>
  );
}
