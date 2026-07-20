// Thin API client for the ToolHub backend.
export interface Tool {
  id: string;
  name: string;
  kind: "static" | "job";
  url: string;
  desc: string;
}

export interface Job {
  id: string;
  tool: string;
  mode: string;
  label: string;
  status: "queued" | "running" | "succeeded" | "failed";
  return_code: number | null;
  outputs?: { name: string; size: number }[];
}

const j = async (r: Response) => {
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
};

export const api = {
  tools: (): Promise<Tool[]> => fetch("/api/tools").then(j),
  htmlModes: () => fetch("/api/html-validation/modes").then(j),
  pdfStatus: () => fetch("/api/pdf-generator/status").then(j),
  job: (id: string): Promise<Job> => fetch(`/api/jobs/${id}`).then(j),
  log: (id: string): Promise<string> => fetch(`/api/jobs/${id}/log`).then((r) => r.text()),
  jobsFor: (tool: string): Promise<Job[]> => fetch(`/api/jobs?tool=${tool}`).then(j),
  post: (url: string, form: FormData): Promise<Job> =>
    fetch(url, { method: "POST", body: form }).then(j),
  downloadUrl: (id: string, name: string) =>
    `/api/jobs/${id}/download?name=${encodeURIComponent(name)}`,
};
