import { useEffect, useRef, useState } from "react";
import { api, Job } from "../api";

// Polls a running job, streams its log tail, and lists downloadable outputs.
export function JobPanel({ jobId, onDone }: { jobId: string; onDone?: () => void }) {
  const [job, setJob] = useState<Job | null>(null);
  const [log, setLog] = useState("");
  const logRef = useRef<HTMLPreElement>(null);

  useEffect(() => {
    let stop = false;
    const tick = async () => {
      try {
        const j = await api.job(jobId);
        const l = await api.log(jobId);
        if (stop) return;
        setJob(j);
        setLog(l);
        if (j.status === "running" || j.status === "queued") {
          setTimeout(tick, 1500);
        } else {
          onDone?.();
        }
      } catch {
        if (!stop) setTimeout(tick, 2500);
      }
    };
    tick();
    return () => {
      stop = true;
    };
  }, [jobId]);

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [log]);

  if (!job) return <div className="panel">Starting job…</div>;

  return (
    <div className="panel job">
      <div className="job-head">
        <span className={`status ${job.status}`}>{job.status}</span>
        <span className="job-label">{job.label || job.mode}</span>
        <span className="job-id">#{job.id}</span>
      </div>
      {log && (
        <pre ref={logRef} className="log">
          {log}
        </pre>
      )}
      {job.outputs && job.outputs.length > 0 && (
        <div className="outputs">
          <strong>Output files</strong>
          <ul>
            {job.outputs.map((o) => (
              <li key={o.name}>
                <a href={api.downloadUrl(job.id, o.name)}>{o.name}</a>
                <span className="muted"> ({Math.round(o.size / 1024)} KB)</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
