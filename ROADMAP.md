# Unified ToolHub — Integration Roadmap (v1)

**Owner:** Engineering Lead
**Date:** 2026-06-30
**Status:** Plan for sign-off (no code yet)
**Decisions locked:** Internal-first → public later · FigCode excluded from v1 · No portal auth/DB in v1 · Integration model = Launcher Shell

---

## 1. Executive summary

We have six independent tools sitting in one folder, built on wildly different stacks. The ask is a single place to access them, with **zero change to how each tool behaves**.

The recommendation is blunt and important: **do not merge the code.** Build a **launcher shell** — one portal UI plus a thin gateway — that runs each tool in its own runtime, untouched. A literal code merge would force rewrites of working tools, which directly violates the "don't change functionality" rule. The shell isolates each tool behind a common front door instead.

**v1 ships 4 tools.** FigCode is deferred (it's a full standalone product with its own DB/auth — out of scope for now). No accounts, no portal database. Built internal-first, but structured so it can be hardened for public exposure later without a rewrite.

---

## 2. Tool inventory (what we actually have)

| Tool | Type | Stack | Runtime needs | v1 integration |
|---|---|---|---|---|
| **css-minifier.html** | Static, client-side | Single HTML + vanilla JS | None (runs in browser) | Embed as-is |
| **webp-converter** | Static, client-side | HTML/JS + static SEO site | None (browser-only conversion) | Embed as-is |
| **html-validation-checker** | Batch CLI | Python (requests, openpyxl) | Network egress to validator.nu + target sites; minutes–hours; resumable | Run behind job API |
| **pdf-generator** | Batch CLI | Python (reportlab, scraping, LLM provider) | API key (Groq/Gemini/Anthropic), egress, **hours-long** runs, real $ cost | Run behind job API |
| **FigCode/figma2code** | Full-stack product | Next.js + NestJS + Postgres + Redis/BullMQ + S3 + JWT | Its own DB/queue/auth; two copies exist | **Deferred** |

Two clean classes emerge:

- **Class A — Static (2 tools):** no server. Drop them into the shell, done.
- **Class B — Python batch (2 tools):** cannot run in a browser. They need a Python process, network egress, and long-running job execution. This is why a backend is non-negotiable for parity — the "no backend at all" idea breaks the moment these tools are in scope.

---

## 3. The core decision: shell, not merge

Three constraints make a code merge the wrong move:

1. **"No functionality change" (your hard rule).** Rewriting a Python CLI into a shared service *is* a functionality change with its own bug surface. The shell runs the existing scripts as-is.
2. **Stack heterogeneity.** Vanilla JS, Python batch, and a NestJS/Next product don't share a runtime. Forcing them into one means lowest-common-denominator rewrites.
3. **Isolation = safety.** If one tool breaks, it can't take the others down. Each stays in its own lane; the shell only routes.

What "shell" means concretely: a portal UI that lists the tools; static tools are embedded directly; Python tools are triggered through a thin API that shells out to the existing scripts and streams back progress/results. The tools' own code is treated as **read-only snapshots** copied into the new folder — the originals are never touched.

---

## 4. Target architecture (v1)

```
                         ┌─────────────────────────┐
   Browser  ───────────► │   Reverse proxy (Caddy)  │
                         └───────────┬─────────────┘
                                     │
              ┌──────────────────────┼──────────────────────┐
              ▼                      ▼                      ▼
     ┌────────────────┐   ┌────────────────────┐   ┌──────────────────┐
     │  Portal UI      │   │  Static tools       │   │  Job API          │
     │ (React + Vite)  │   │  css-minifier /     │   │ (FastAPI)         │
     │  tool launcher  │   │  webp-converter     │   │  submit/status/   │
     └────────────────┘   │  served as files    │   │  download         │
                          └────────────────────┘   └─────────┬────────┘
                                                              │ subprocess
                                                  ┌───────────┴───────────┐
                                                  ▼                       ▼
                                        html-validation-checker    pdf-generator
                                        (existing scripts, run as-is, resumable)
```

- **Static tools** are served straight off disk — no proxying logic, no rewrite.
- **Job API** is a thin FastAPI wrapper. It launches each Python tool as a subprocess, tags the run with a job ID, and reuses the tools' **existing JSONL progress/resume files** as the source of truth for status. No new state model invented.
- **No database in v1.** Job records and outputs live on the filesystem (a `jobs/<id>/` directory per run). The tools already write `.jsonl` progress and `.xlsx`/PDF outputs — we lean on that.
- **Secrets stay server-side.** API keys live in the backend `.env`, never shipped to the browser.

---

## 5. Tech stack (final pick + why)

| Layer | Choice | Why |
|---|---|---|
| Portal UI | **React + Vite** | A launcher needs no SSR. Vite is fast, trivial to build to static files, easy to host behind the proxy. (Next.js is overkill here.) |
| Backend / Job API | **FastAPI + Uvicorn** | Python — same language as the two batch tools, so it can import/exec them directly with no FFI. Async-friendly for long jobs. Auto OpenAPI docs. |
| Job execution | **FastAPI BackgroundTasks (v1)** | Simplest thing that works. Documented upgrade path → **Celery/RQ + Redis** when we need real concurrency or multi-worker. |
| Static + routing | **Caddy** | One config, automatic local TLS, dead-simple reverse proxy. (nginx is the alternative if ops prefers it.) |
| Packaging | **Docker Compose** | One `docker compose up` brings up proxy + UI + API. Keeps the Python env reproducible and isolated. |
| State | **Filesystem (no DB)** | Matches the no-DB decision. JSONL + output files. Postgres/Redis are the *future* upgrade, not v1. |

**Deliberately deferred** (the public-later hardening slots, designed-in but empty in v1): auth provider, per-user history DB, rate limiting, secret manager. The architecture reserves room for each so adding them later isn't a teardown.

---

## 6. Risks and how the design absorbs them

- **Hours-long runs (pdf-generator).** Async jobs + polling; the tool's built-in resume means a crash doesn't lose work. UI shows live progress from the JSONL file.
- **Real money (pdf-generator can cost $80–120/full run).** Server-side keys, an explicit "confirm before large run" gate, and per-job scope limits (e.g. single volume) surfaced in the UI.
- **Network egress / firewall.** validator.nu, scraping targets, and LLM APIs all need outbound access. The host running the backend must have egress — must confirm on the chosen internal box.
- **Concurrency.** The Python tools assume single-flight (sequential). v1 enforces one active job per tool; the Redis/queue upgrade lifts that later.
- **Public-later exposure.** No auth in v1 is fine internally. The proxy + reserved auth slot mean we bolt on a gateway/login before it ever faces the internet — not a rewrite.
- **FigCode re-entry.** When it comes back in scope we decide which of the two copies is canonical and run it as its own container linked from the portal — not merged in.

---

## 7. Phased plan

**Phase 0 — Scaffold (0.5 day).** Create the new `unified-toolhub/` folder, copy the 4 tools in as read-only snapshots, lay down repo + Docker Compose skeleton. Originals untouched.

**Phase 1 — Portal + static tools (1–2 days).** React/Vite launcher; embed css-minifier and webp-converter. Demoable quick win — half the scope works end-to-end with no backend.

**Phase 2 — Job API + Python tools (3–5 days).** FastAPI wrapper around html-validation-checker and pdf-generator. Submit job → poll status (off existing JSONL) → download output. UI forms for each tool's inputs/flags.

**Phase 3 — Package + internal deploy (1–2 days).** Caddy proxy, Compose wiring, server-side secrets, deploy to the internal host. Egress + API keys validated here.

**Phase 4 — Later (not v1).** Portal auth, per-user history DB, public hardening (rate limits, secret manager), FigCode onboarding.

**Rough v1 effort: ~1.5–2 weeks** of focused work.

---

## 8. Proposed new folder layout (isolated — existing folders untouched)

```
unified-toolhub/
├── ROADMAP.md                 ← this file
├── docker-compose.yml
├── Caddyfile
├── portal/                    ← React + Vite launcher
├── api/                       ← FastAPI job runner
│   └── jobs/                  ← per-run dirs (filesystem state, no DB)
└── tools/                     ← READ-ONLY snapshots copied in Phase 0
    ├── css-minifier/
    ├── webp-converter/
    ├── html-validation-checker/
    └── pdf-generator/
```

---

## 9. What I need from you to start the build

1. **Internal host** — which machine/server v1 runs on, and confirmation it has outbound network access.
2. **API key(s)** for pdf-generator — which provider (Groq is free; Anthropic/Gemini are options).
3. **Sign-off on the stack** in section 5 (React/Vite + FastAPI + Caddy + Compose).
4. Acknowledgement that tools are copied as **read-only snapshots** (we never edit the originals).

(FigCode's two-copy question is parked until Phase 4.)

---

## 10. Definition of done — v1

- One URL opens the portal; all 4 tools reachable from it.
- css-minifier and webp-converter behave **identically** to standalone.
- html-validation-checker and pdf-generator run to completion via the UI, with progress and downloadable output, behaving identically to CLI runs.
- Originals in the parent folder are byte-for-byte unchanged.
- `docker compose up` brings the whole thing online on the internal host.
