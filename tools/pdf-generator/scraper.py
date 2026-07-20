"""
scraper.py — Web scraper for official Indian government sources
Fetches raw text/data from RBI, Budget, NITI Aayog, PIB, MoSPI, etc.
"""

import time
import re
import logging
from typing import Optional
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from config import (
    REQUEST_HEADERS, SCRAPE_DELAY, REQUEST_TIMEOUT,
    MAX_RETRIES, SOURCES
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger("scraper")


# ─────────────────────────────────────────────────────────────────────────────
#  Low-level helpers
# ─────────────────────────────────────────────────────────────────────────────

def _get(url: str, retries: int = MAX_RETRIES) -> Optional[requests.Response]:
    """HTTP GET with retry logic and polite delay."""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(
                url,
                headers=REQUEST_HEADERS,
                timeout=REQUEST_TIMEOUT,
                verify=False,           # Some GOI sites have cert issues
            )
            resp.raise_for_status()
            time.sleep(SCRAPE_DELAY)
            return resp
        except Exception as exc:
            log.warning(f"Attempt {attempt}/{retries} failed for {url}: {exc}")
            time.sleep(SCRAPE_DELAY * attempt)
    log.error(f"All retries exhausted for {url}")
    return None


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _clean(text: str) -> str:
    """Remove excess whitespace / control chars."""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ─────────────────────────────────────────────────────────────────────────────
#  Page text extractor
# ─────────────────────────────────────────────────────────────────────────────

def fetch_page_text(url: str) -> str:
    """
    Fetch a URL and return its main readable text (strips nav, scripts, ads).
    Returns empty string on failure.
    """
    resp = _get(url)
    if resp is None:
        return ""

    soup = _soup(resp.text)

    # Remove boilerplate tags
    for tag in soup(["script", "style", "nav", "header", "footer",
                     "iframe", "noscript", "aside", "form"]):
        tag.decompose()

    # Prefer <main> or <article> if present
    main = soup.find("main") or soup.find("article") or soup.body
    if main is None:
        return ""

    return _clean(main.get_text(separator=" "))


# ─────────────────────────────────────────────────────────────────────────────
#  Domain-specific scrapers
# ─────────────────────────────────────────────────────────────────────────────

def scrape_rbi_monetary_policy() -> str:
    """Fetch latest MPC resolution and key policy rates from RBI website."""
    base = "https://www.rbi.org.in"
    texts = []

    # MPC resolution list page
    resp = _get(f"{base}/Scripts/BS_ViewMonetaryPolicy.aspx")
    if resp:
        soup = _soup(resp.text)
        # Grab first few resolution links
        links = soup.select("a[href*='monetary_policy']")[:3]
        for a in links:
            href = a.get("href", "")
            if not href.startswith("http"):
                href = base + href
            texts.append(fetch_page_text(href))

    # RBI key rates page
    rates_text = fetch_page_text(
        "https://www.rbi.org.in/scripts/bs_viewcontent.aspx?Id=2009"
    )
    texts.append(rates_text)

    # RBI Annual Report landing
    texts.append(fetch_page_text(
        "https://www.rbi.org.in/Scripts/AnnualReportMainPage.aspx"
    ))

    return "\n\n".join(t for t in texts if t)


def scrape_economic_survey_overview() -> str:
    """Scrape Economic Survey landing page for chapter summaries and highlights."""
    texts = []
    for url in SOURCES["economic_survey"]:
        if url.endswith(".pdf"):
            continue          # PDFs handled separately
        texts.append(fetch_page_text(url))

    # Also try MoSPI press releases
    texts.append(fetch_page_text("https://mospi.gov.in/press-release"))
    return "\n\n".join(t for t in texts if t)


def scrape_budget_highlights() -> str:
    """Scrape Union Budget website for key numbers and announcements."""
    texts = []
    for url in SOURCES["budget"]:
        if url.endswith(".pdf"):
            continue
        texts.append(fetch_page_text(url))

    # Finance Ministry press releases
    texts.append(fetch_page_text(
        "https://www.finmin.nic.in/press-release"
    ))
    return "\n\n".join(t for t in texts if t)


def scrape_niti_sdg() -> str:
    """Scrape NITI Aayog SDG India Index page."""
    texts = [
        fetch_page_text("https://www.niti.gov.in/sdg-india-index-dashboard"),
        fetch_page_text("https://sdgindiaindex.niti.gov.in/"),
        fetch_page_text("https://www.niti.gov.in/sites/default/files/"
                        "2023-12/SDG-India-Index-2023-24.pdf"),
    ]
    return "\n\n".join(t for t in texts if t)


def scrape_pib_recent(keyword: str = "economy", pages: int = 2) -> str:
    """Scrape recent PIB press releases matching a keyword."""
    base = "https://pib.gov.in"
    texts = []
    for page in range(1, pages + 1):
        url = (f"{base}/PressReleasePage.aspx?PRID=&Lang=1&Reg=3"
               f"&Min=0&strDate=&endDate=&keyword={keyword}&page={page}")
        resp = _get(url)
        if resp is None:
            continue
        soup = _soup(resp.text)
        # Collect article links
        for a in soup.select("a[href*='PressRelease']")[:10]:
            href = a.get("href", "")
            if not href.startswith("http"):
                href = base + "/" + href.lstrip("/")
            texts.append(fetch_page_text(href))
    return "\n\n".join(t for t in texts if t)


def scrape_schemes_pib() -> str:
    """Aggregate PIB content on government schemes."""
    keywords = ["PM-KISAN", "MGNREGA", "Ayushman", "PMJDY", "Mudra", "PLI"]
    all_text = []
    for kw in keywords:
        all_text.append(scrape_pib_recent(keyword=kw, pages=1))
    return "\n\n".join(all_text)


def scrape_rbi_reports() -> str:
    """Get key RBI report summaries (FSR, Currency, RCA, etc.)."""
    urls = [
        "https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=22676",  # FSR
        "https://www.rbi.org.in/Scripts/AnnualReportMainPage.aspx",
        "https://rbi.org.in/Scripts/PublicationsView.aspx?id=22678",
        "https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=22532",
    ]
    texts = [fetch_page_text(u) for u in urls]
    return "\n\n".join(t for t in texts if t)


# ─────────────────────────────────────────────────────────────────────────────
#  Master scrape runner  (returns dict of context per volume)
# ─────────────────────────────────────────────────────────────────────────────

def gather_all_context() -> dict:
    """
    Run all scrapers and return a context dict keyed by volume.
    This is called once before PDF generation to populate AI prompts.
    """
    log.info("🌐  Gathering web context — this may take a few minutes …")

    ctx = {}

    log.info("  → Economic Survey sources …")
    ctx["vol1"] = scrape_economic_survey_overview()

    log.info("  → Budget sources …")
    ctx["vol2"] = scrape_budget_highlights()

    log.info("  → RBI sources …")
    ctx["vol3"] = scrape_rbi_monetary_policy() + "\n\n" + scrape_rbi_reports()

    log.info("  → NITI Aayog / SDG sources …")
    ctx["vol4"] = scrape_niti_sdg()

    log.info("  → Government Schemes (PIB) …")
    ctx["vol5"] = scrape_schemes_pib()

    log.info("✅  Web context gathered.")
    return ctx


if __name__ == "__main__":
    # Quick smoke-test
    ctx = gather_all_context()
    for k, v in ctx.items():
        print(f"\n{'='*60}")
        print(f"  {k}  ({len(v)} chars)")
        print(v[:500])
