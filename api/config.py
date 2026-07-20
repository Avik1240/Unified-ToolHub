"""Central paths + settings for the ToolHub API. No DB — filesystem only."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except Exception:  # dotenv optional; env vars still work
    pass

API_DIR = Path(__file__).resolve().parent
ROOT_DIR = API_DIR.parent
TOOLS_DIR = ROOT_DIR / "tools"
JOBS_DIR = API_DIR / "jobs"
PORTAL_DIST = ROOT_DIR / "portal" / "dist"

JOBS_DIR.mkdir(parents=True, exist_ok=True)

# Tool script locations (read-only snapshots)
HVC_DIR = TOOLS_DIR / "html-validation-checker"
PDF_DIR = TOOLS_DIR / "pdf-generator"

# Which Python interpreter runs the wrapped tools.
TOOL_PYTHON = os.getenv("TOOL_PYTHON", "python3")

# PDF generator provider/key detection (v1: execution gated until a key exists)
PDF_PROVIDER = os.getenv("PROVIDER", "").strip().lower()
_PROVIDER_ENV = {
    "groq": "GROQ_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "ollama": None,  # local, no key
}


def pdf_key_available() -> bool:
    """True only if a usable provider + key (or ollama) is configured."""
    if not PDF_PROVIDER or PDF_PROVIDER not in _PROVIDER_ENV:
        return False
    if PDF_PROVIDER == "ollama":
        return True
    env_var = _PROVIDER_ENV[PDF_PROVIDER]
    val = os.getenv(env_var, "")
    return bool(val) and not val.endswith("...")
