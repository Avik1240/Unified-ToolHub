"""
config.py — Central configuration for RBI Grade B 2026 Handbook Generator
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── API ───────────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL: str      = os.getenv("CLAUDE_MODEL", "claude-opus-4-6")
MAX_TOKENS: int        = int(os.getenv("MAX_TOKENS_PER_SECTION", "4000"))
API_CALL_DELAY: float  = float(os.getenv("API_CALL_DELAY", "1"))

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "output_handbooks"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Web scraping ──────────────────────────────────────────────────────────────
SCRAPE_DELAY: float = float(os.getenv("SCRAPE_DELAY", "2"))
REQUEST_TIMEOUT: int = 30
MAX_RETRIES: int     = 3
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# ── Official data sources ──────────────────────────────────────────────────────
SOURCES = {
    "economic_survey": [
        "https://www.indiabudget.gov.in/economicsurvey/",
        "https://www.indiabudget.gov.in/doc/estat/echap01.pdf",
    ],
    "budget": [
        "https://www.indiabudget.gov.in/",
        "https://www.indiabudget.gov.in/doc/Budget_Speech.pdf",
        "https://www.indiabudget.gov.in/doc/rec/allsbe.pdf",
    ],
    "rbi": [
        "https://www.rbi.org.in/Scripts/AnnualReportMainPage.aspx",
        "https://www.rbi.org.in/Scripts/BS_ViewMonetaryPolicy.aspx",
        "https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=22676",
        "https://rbi.org.in/scripts/fs_overview.aspx",
    ],
    "niti": [
        "https://www.niti.gov.in/sdg-india-index-dashboard",
        "https://sdgindiaindex.niti.gov.in/",
    ],
    "pib": [
        "https://pib.gov.in/PressRelease.aspx",
    ],
    "mospi": [
        "https://www.mospi.gov.in/",
        "https://mospi.gov.in/sites/default/files/press_release/nad_31jan2025.pdf",
    ],
}

# ── Volume definitions ─────────────────────────────────────────────────────────
VOLUMES = {
    1: {
        "title":    "Economic Survey 2025-26 Master Handbook",
        "filename": "Vol1_Economic_Survey_2025_26.pdf",
        "subtitle": "Complete Reference for RBI Grade B 2026 — Phase 1 + Phase 2 + Interview",
        "color":    (0.05, 0.25, 0.55),   # deep blue
        "pages_target": 150,
    },
    2: {
        "title":    "Union Budget 2026-27 Master Handbook",
        "filename": "Vol2_Union_Budget_2026_27.pdf",
        "subtitle": "Complete Reference for RBI Grade B 2026 — Phase 1 + Phase 2 + Interview",
        "color":    (0.55, 0.10, 0.10),   # deep red
        "pages_target": 150,
    },
    3: {
        "title":    "RBI Master Handbook",
        "filename": "Vol3_RBI_Master_Handbook.pdf",
        "subtitle": "Complete Reference for RBI Grade B 2026 — Phase 1 + Phase 2 + Interview",
        "color":    (0.10, 0.45, 0.25),   # deep green
        "pages_target": 200,
    },
    4: {
        "title":    "SDG Master Handbook",
        "filename": "Vol4_SDG_Master_Handbook.pdf",
        "subtitle": "Complete Reference for RBI Grade B 2026 — Phase 1 + Phase 2 + Interview",
        "color":    (0.50, 0.15, 0.55),   # deep purple
        "pages_target": 100,
    },
    5: {
        "title":    "Government Schemes Master Handbook",
        "filename": "Vol5_Government_Schemes_Master_Handbook.pdf",
        "subtitle": "Complete Reference for RBI Grade B 2026 — Phase 1 + Phase 2 + Interview",
        "color":    (0.55, 0.35, 0.05),   # deep amber
        "pages_target": 300,
    },
}

# ── PDF styling ────────────────────────────────────────────────────────────────
PDF_STYLE = {
    "page_size":     "A4",
    "margin_top":    72,
    "margin_bottom": 72,
    "margin_left":   60,
    "margin_right":  60,
    "font_title":    "Helvetica-Bold",
    "font_heading":  "Helvetica-Bold",
    "font_body":     "Helvetica",
    "font_mono":     "Courier",
    "size_h1":       22,
    "size_h2":       16,
    "size_h3":       13,
    "size_h4":       11,
    "size_body":     10,
    "size_small":    8,
    "leading_body":  14,
    "leading_h1":    28,
    "table_row_height": 18,
}
