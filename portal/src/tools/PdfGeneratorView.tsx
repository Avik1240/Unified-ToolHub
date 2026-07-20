import { useEffect, useState } from "react";
import { api } from "../api";
import { JobPanel } from "./JobPanel";

interface PdfStatus {
  available: boolean;
  provider: string | null;
  reason: string | null;
  volumes: { id: number; label: string }[];
}

export function PdfGeneratorView() {
  const [status, setStatus] = useState<PdfStatus | null>(null);
  const [volume, setVolume] = useState(1);
  const [skipScrape, setSkipScrape] = useState(true);
  const [jobId, setJobId] = useState<string | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.pdfStatus().then(setStatus).catch((e) => setErr(String(e)));
  }, []);

  const run = async () => {
    setErr("");
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("volume", String(volume));
      fd.append("skip_scrape", String(skipScrape));
      const job = await api.post("/api/pdf-generator/generate", fd);
      setJobId(job.id);
    } catch (e) {
      setErr(String(e instanceof Error ? e.message : e));
    } finally {
      setBusy(false);
    }
  };

  if (!status) return <div className="panel">Loading…</div>;

  return (
    <div className="tool-view">
      {!status.available && (
        <div className="comingsoon">
          <span className="cs-badge">Coming soon</span>
          <p>
            PDF generation is fully wired up, but execution needs an AI provider
            API key. {status.reason}
          </p>
          <p className="muted">
            Add <code>PROVIDER</code> + key to <code>api/.env</code> and restart
            the API to enable. Until then you can review the options below.
          </p>
        </div>
      )}

      <p className="muted desc">
        Generates RBI Grade B 2026 handbook PDFs, one volume at a time. Long
        running (can take hours per volume) and uses paid/free AI tokens.
      </p>

      <div className="form">
        <label className="field">
          <span>Volume</span>
          <select value={volume} onChange={(e) => setVolume(Number(e.target.value))}>
            {status.volumes.map((v) => (
              <option key={v.id} value={v.id}>
                {v.label}
              </option>
            ))}
          </select>
        </label>
        <label className="field checkbox">
          <input
            type="checkbox"
            checked={skipScrape}
            onChange={(e) => setSkipScrape(e.target.checked)}
          />
          <span>Skip web scraping (faster)</span>
        </label>
        <button
          className="run"
          onClick={run}
          disabled={busy || !status.available}
          title={status.available ? "" : "Disabled until an API key is configured"}
        >
          {status.available ? (busy ? "Starting…" : "Generate") : "Disabled"}
        </button>
      </div>

      {err && <div className="banner error">{err}</div>}
      {jobId && <JobPanel jobId={jobId} />}
    </div>
  );
}
