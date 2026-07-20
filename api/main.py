"""ToolHub API — launcher gateway.

Serves: the portal UI, the two static tools as-is, and the job API for the two
Python tools. No DB; filesystem-backed jobs. No auth in v1.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from config import PORTAL_DIST, TOOLS_DIR
from routers import html_validation, job_status, pdf_generator

app = FastAPI(title="Unified ToolHub API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # internal-only in v1; tighten for public exposure
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(html_validation.router)
app.include_router(pdf_generator.router)
app.include_router(job_status.router)


@app.get("/api/tools")
def tools_catalog():
    """The launcher manifest the portal renders."""
    return [
        {"id": "css-minifier", "name": "CSS Minifier", "kind": "static",
         "url": "/tools/css-minifier.html",
         "desc": "Minify CSS in the browser. Fully client-side."},
        {"id": "webp-converter", "name": "WebP Converter", "kind": "static",
         "url": "/tools/webp-converter.html",
         "desc": "Convert images to/from WebP. Runs entirely in your browser."},
        {"id": "html-validation-checker", "name": "HTML Validation Checker",
         "kind": "job", "url": "/app/html-validation-checker",
         "desc": "W3C-validate URLs, crawl sites, find broken links, audit compliance."},
        {"id": "pdf-generator", "name": "PDF Generator", "kind": "job",
         "url": "/app/pdf-generator",
         "desc": "Generate RBI Grade B handbook PDFs. (Execution needs an AI key.)"},
    ]


@app.get("/api/health")
def health():
    return {"ok": True}


# --- static tools, served byte-for-byte as the originals ---
app.mount("/tools", StaticFiles(directory=str(TOOLS_DIR)), name="tools")


# --- portal SPA (built by Vite into portal/dist) ---
if PORTAL_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(PORTAL_DIST / "assets")),
              name="portal-assets")

    @app.get("/", response_class=HTMLResponse)
    @app.get("/app/{path:path}", response_class=HTMLResponse)
    def spa(path: str = ""):
        return FileResponse(str(PORTAL_DIST / "index.html"))
else:
    @app.get("/", response_class=HTMLResponse)
    def no_build():
        return HTMLResponse(
            "<h1>ToolHub API is running</h1>"
            "<p>Portal not built yet. Run <code>npm install &amp; npm run build</code> "
            "in <code>portal/</code>, or use the dev server.</p>"
            "<p>API docs: <a href='/docs'>/docs</a></p>"
        )
