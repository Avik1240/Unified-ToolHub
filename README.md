# Unified ToolHub

One launcher for the team's tools. Each tool keeps its own runtime — the hub is
a portal UI + a thin API gateway in front of them. **No tool's behaviour is
changed.** Originals in the parent folder are never touched; `tools/` holds
read-only snapshots.

## What's integrated (v1)

| Tool | Type | Status |
|---|---|---|
| CSS Minifier | static, in-browser | ✅ live |
| WebP Converter | static, in-browser | ✅ live |
| HTML Validation Checker (4 modes) | Python job | ✅ live |
| PDF Generator | Python job | ✅ wired — execution **gated until an AI key is set** ("Coming soon") |

FigCode is intentionally out of v1.

## Run it (Docker — recommended)

```bash
cp api/.env.example api/.env     # leave PDF keys blank to keep it "coming soon"
docker compose up --build
# open http://localhost:8080
```

## Run it (local dev, no Docker)

Two terminals:

```bash
# 1) API
cd api
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8000

# 2) Portal
cd portal
npm install
npm run dev        # http://localhost:5173 (proxies /api + /tools to :8000)
```

For a single-process run, build the portal once (`cd portal && npm run build`)
and just run the API — it serves `portal/dist`, the static tools, and the API
together on :8000.

## Enabling the PDF Generator later

Edit `api/.env`:

```
PROVIDER=groq          # groq is free; gemini / anthropic / openai also supported
GROQ_API_KEY=gsk_...
```

Restart the API. The "Coming soon" banner disappears and Generate is enabled.

## How it's wired

- **Static tools** (`tools/*.html`) are served byte-for-byte at `/tools/...` and
  embedded in the portal via iframe.
- **Python tools** run as subprocesses through the job API. Each run gets
  `api/jobs/<id>/` with its log, the tool's own JSONL progress, and output
  files. Status/log/downloads are polled by the portal.
- **No DB.** All job state is on the filesystem. One job per tool at a time
  (these tools assume sequential runs).

## Notes / requirements

- The HTML validator and PDF generator need **outbound network access** from
  the host (validator.nu, target sites, AI APIs).
- Secrets live only in `api/.env` (gitignored) — never shipped to the browser.
- Public exposure later: put auth in the `Caddyfile` slot and tighten CORS in
  `api/main.py`.

See `ROADMAP.md` for the full plan and phase breakdown.
