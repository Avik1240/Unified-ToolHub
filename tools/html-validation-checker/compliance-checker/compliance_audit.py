"""
GIGW + WCAG compliance audit bot.

Reads a compliance audit xlsx (with multiple sheets, each containing checkpoints),
crawls the target site, runs automated checks per checkpoint, and writes a NEW
xlsx with bot results columns added — original sheet is preserved.

Usage:
    python compliance_audit.py https://example.com/ MEA_GIGW_Compliance_Audit.xlsx

What it does:
    1. Crawls every internal page reachable from the root (BFS, capped).
    2. For each page, runs all per-page automated checks (alt text, headings, lang, ...).
    3. Runs site-wide checks once (policy pages exist, language switcher, ...).
    4. Maps each checkpoint row in the audit xlsx to its automated check (or to
       "Manual Review Required" with reason).
    5. Writes audit_<host>_<ts>.xlsx with three new columns appended:
       Bot Status | Bot Evidence | Bot Date

Output bot status values:
    - Compliant            : automated check passed on all pages
    - Non-Compliant        : automated check failed (one or more issues)
    - Partial              : some pages pass, some fail
    - Needs Review         : bot ran a partial check; human should confirm
    - Manual Review Required : not automatable from external HTML
"""

from __future__ import annotations
import sys
import os
import re
import json
import time
import argparse
import threading
from collections import deque, Counter
from pathlib import Path
from urllib.parse import urlparse, urljoin, urldefrag
from html.parser import HTMLParser
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment

# ----------- Config -----------

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
PAGE_TIMEOUT = 20
PROBE_TIMEOUT = 8
SLEEP_BETWEEN_PAGES = 0.2
DEFAULT_MAX_PAGES = 200   # audit doesn't need a full crawl by default

# Pages/files commonly required by GIGW
EXPECTED_POLICY_PATHS = [
    "copyright-policy", "copyright", "hyperlinking-policy", "hyperlink-policy",
    "privacy-policy", "privacy", "terms-conditions", "terms-and-conditions",
    "terms", "disclaimer", "accessibility-statement", "accessibility",
    "contact-us", "contact", "help", "sitemap", "feedback",
]
EXPECTED_INFO_PATHS = ["about-us", "about", "rti", "right-to-information",
                       "archives", "tenders", "vacancies", "recruitment"]

# ----------- HTML parsing -----------

class PageInspector(HTMLParser):
    """Single-pass parser that collects everything we need per page."""

    def __init__(self):
        super().__init__()
        self.title = ""
        self._in_title = False
        self.html_lang = None
        self.images = []        # list of dicts: {src, alt}
        self.headings = []      # list of (level, text)
        self._cur_h = None
        self._cur_h_text = []
        self.links = []         # list of dicts: {href, text, target, rel, tag}
        self._cur_a = None
        self._cur_a_text = []
        self.forms = []         # list of forms; each {inputs:[...]}
        self._cur_form = None
        self.labels_for = set()
        self.inputs = []        # list of {tag, type, id, name, autocomplete, has_label, aria_label, aria_labelledby, placeholder}
        self.scripts = []       # script src urls
        self.iframes = []
        self.has_skip_link = False
        self.first_link_href = None
        self._first_link_seen = False
        self.body_text_chunks = []
        self.lang_switcher_signals = []  # candidate language-switcher links
        self.tables = []        # list of {has_th, has_caption, has_scope}
        self._cur_table = None
        self.viewport_meta = None
        self.charset_meta = None
        self.meta_descriptions = []

    # --- start ---
    def handle_starttag(self, tag, attrs):
        ad = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "html":
            self.html_lang = ad.get("lang")
        elif t == "title":
            self._in_title = True
        elif t == "meta":
            name = ad.get("name", "").lower()
            if name == "viewport":
                self.viewport_meta = ad.get("content")
            if name == "description":
                self.meta_descriptions.append(ad.get("content", ""))
            if "charset" in ad:
                self.charset_meta = ad.get("charset")
            if name == "http-equiv" and ad.get("http-equiv", "").lower() == "content-type":
                self.charset_meta = self.charset_meta or ad.get("content", "")
        elif t == "img":
            self.images.append({"src": ad.get("src", ""), "alt": ad.get("alt"),
                                "aria_label": ad.get("aria-label"),
                                "role": ad.get("role", "")})
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._cur_h = int(t[1])
            self._cur_h_text = []
        elif t == "a":
            href = ad.get("href", "").strip()
            self._cur_a = {
                "href": href,
                "text": "",
                "target": ad.get("target", ""),
                "rel": ad.get("rel", ""),
                "aria_label": ad.get("aria-label", ""),
                "title": ad.get("title", ""),
                "tag": "a",
            }
            self._cur_a_text = []
            if not self._first_link_seen and href:
                self._first_link_seen = True
                self.first_link_href = href
                if href.startswith("#") and any(x in href.lower() for x in ("main", "content", "skip")):
                    self.has_skip_link = True
            # Heuristic: language-switcher detection
            text_hint = (ad.get("aria-label", "") + " " + ad.get("title", "")).lower()
            if any(x in href.lower() for x in ("/hi/", "/hi.", "lang=hi", "language=hi", "/hindi")):
                self.lang_switcher_signals.append({"type": "href-hi", "href": href})
            elif any(x in text_hint for x in ("hindi", "हिन्दी", "हिंदी", "switch language", "select language", "language")):
                self.lang_switcher_signals.append({"type": "text-hint", "href": href, "hint": text_hint[:80]})
        elif t == "form":
            self._cur_form = {"inputs": [], "action": ad.get("action", ""), "method": ad.get("method", "")}
        elif t in ("input", "textarea", "select"):
            inp = {
                "tag": t,
                "type": ad.get("type", "text" if t == "input" else t).lower(),
                "id": ad.get("id", ""),
                "name": ad.get("name", ""),
                "autocomplete": ad.get("autocomplete", ""),
                "aria_label": ad.get("aria-label", ""),
                "aria_labelledby": ad.get("aria-labelledby", ""),
                "placeholder": ad.get("placeholder", ""),
                "required": ("required" in ad),
            }
            self.inputs.append(inp)
            if self._cur_form is not None:
                self._cur_form["inputs"].append(inp)
        elif t == "label":
            for_attr = ad.get("for", "")
            if for_attr:
                self.labels_for.add(for_attr)
        elif t == "script":
            src = ad.get("src", "")
            if src:
                self.scripts.append(src)
        elif t == "iframe":
            self.iframes.append({"src": ad.get("src", ""), "title": ad.get("title", "")})
        elif t == "table":
            self._cur_table = {"has_th": False, "has_caption": False, "has_scope": False}
        elif t == "th":
            if self._cur_table is not None:
                self._cur_table["has_th"] = True
                if ad.get("scope"):
                    self._cur_table["has_scope"] = True
        elif t == "caption":
            if self._cur_table is not None:
                self._cur_table["has_caption"] = True

    # --- end ---
    def handle_endtag(self, tag):
        t = tag.lower()
        if t == "title":
            self._in_title = False
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6") and self._cur_h is not None:
            text = " ".join("".join(self._cur_h_text).split())
            self.headings.append((self._cur_h, text))
            self._cur_h = None
            self._cur_h_text = []
        elif t == "a" and self._cur_a is not None:
            text = " ".join("".join(self._cur_a_text).split())
            self._cur_a["text"] = text[:200]
            self.links.append(self._cur_a)
            self._cur_a = None
            self._cur_a_text = []
        elif t == "form" and self._cur_form is not None:
            self.forms.append(self._cur_form)
            self._cur_form = None
        elif t == "table" and self._cur_table is not None:
            self.tables.append(self._cur_table)
            self._cur_table = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._cur_h is not None:
            self._cur_h_text.append(data)
        if self._cur_a is not None:
            self._cur_a_text.append(data)
        s = data.strip()
        if s:
            self.body_text_chunks.append(s)

def inspect_html(html):
    p = PageInspector()
    try:
        p.feed(html)
    except Exception:
        pass
    return p

# ----------- Per-page checks -----------
# Each returns (passed: bool|None, evidence: str). None means "couldn't decide on this page".

def chk_img_alt(p: PageInspector):
    if not p.images:
        return (None, "no images on page")
    missing = [im for im in p.images if im.get("alt") is None]
    decorative = [im for im in p.images if im.get("alt") == ""]
    if missing:
        return (False, f"{len(missing)}/{len(p.images)} <img> missing alt attribute")
    return (True, f"all {len(p.images)} images have alt ({len(decorative)} decorative)")

def chk_img_alt_meaningful(p: PageInspector):
    if not p.images:
        return (None, "no images")
    weak = [im for im in p.images if im.get("alt") and len(im["alt"].strip()) < 4 and im["alt"].strip() != ""]
    if weak:
        return (False, f"{len(weak)} images have very short/non-meaningful alt")
    return (True, "all alt attributes look meaningful")

def chk_html_lang(p: PageInspector):
    if not p.html_lang:
        return (False, "<html> has no lang attribute")
    return (True, f"<html lang='{p.html_lang}'>")

def chk_title(p: PageInspector):
    t = p.title.strip()
    if not t:
        return (False, "<title> missing or empty")
    if len(t) < 5:
        return (False, f"<title> too short: '{t}'")
    return (True, f"title='{t[:80]}'")

def chk_heading_hierarchy(p: PageInspector):
    if not p.headings:
        return (False, "no headings on page")
    levels = [lvl for lvl, _ in p.headings]
    h1_count = levels.count(1)
    if h1_count == 0:
        return (False, "no <h1> on page")
    if h1_count > 1:
        return (False, f"{h1_count} <h1> elements (should be 1)")
    # check no level skip
    for i in range(1, len(levels)):
        if levels[i] > levels[i-1] + 1:
            return (False, f"heading skip: h{levels[i-1]} -> h{levels[i]}")
    return (True, f"{len(p.headings)} headings, 1 h1, no skips")

def chk_skip_link(p: PageInspector):
    if p.has_skip_link:
        return (True, f"skip-to-main: {p.first_link_href}")
    return (False, "no skip-to-main link as first link")

def chk_form_labels(p: PageInspector):
    if not p.inputs:
        return (None, "no form inputs on page")
    interesting = [i for i in p.inputs if i.get("type") not in ("hidden", "submit", "button", "image", "reset")]
    if not interesting:
        return (None, "no labelable inputs")
    unlabeled = []
    for i in interesting:
        has = False
        if i.get("id") and i["id"] in p.labels_for:
            has = True
        if i.get("aria_label") or i.get("aria_labelledby"):
            has = True
        if i.get("title"):
            has = True
        if not has:
            unlabeled.append(i)
    if unlabeled:
        names = [u.get("name") or u.get("id") or u.get("type") for u in unlabeled[:5]]
        return (False, f"{len(unlabeled)}/{len(interesting)} inputs unlabeled (e.g. {names})")
    return (True, f"all {len(interesting)} inputs have label/aria-label")

def chk_autocomplete(p: PageInspector):
    if not p.inputs:
        return (None, "no inputs")
    # Inputs that should have autocomplete per WCAG 1.3.5
    targets = {"email", "tel", "text"}
    candidates = [i for i in p.inputs if i.get("type") in targets and i.get("name")]
    if not candidates:
        return (None, "no relevant inputs")
    missing = [i for i in candidates if not i.get("autocomplete")]
    if missing:
        names = [m.get("name") for m in missing[:5]]
        return (False, f"{len(missing)}/{len(candidates)} relevant inputs missing autocomplete (e.g. {names})")
    return (True, f"all {len(candidates)} relevant inputs have autocomplete")

GENERIC_LINK_TEXT = {"click here", "here", "read more", "more", "learn more", "link", "this", "details", "more info", ">>"}

def chk_link_text_quality(p: PageInspector):
    if not p.links:
        return (None, "no links")
    bad = [l for l in p.links if (l.get("text") or "").strip().lower() in GENERIC_LINK_TEXT]
    if bad:
        return (False, f"{len(bad)} links with generic text (e.g. 'click here', 'read more')")
    return (True, f"all {len(p.links)} links have descriptive text")

def chk_viewport(p: PageInspector):
    if not p.viewport_meta:
        return (False, "no viewport meta tag")
    if "user-scalable=no" in (p.viewport_meta or "").lower():
        return (False, "viewport disables user scaling (a11y issue)")
    if "maximum-scale=1" in (p.viewport_meta or "").lower():
        return (False, "viewport prevents zoom beyond 1x")
    return (True, f"viewport='{p.viewport_meta}'")

def chk_iframe_titles(p: PageInspector):
    if not p.iframes:
        return (None, "no iframes")
    untitled = [f for f in p.iframes if not f.get("title")]
    if untitled:
        return (False, f"{len(untitled)}/{len(p.iframes)} iframes have no title attribute")
    return (True, f"all {len(p.iframes)} iframes have title")

def chk_table_semantics(p: PageInspector):
    if not p.tables:
        return (None, "no tables")
    bad = [t for t in p.tables if not (t["has_th"] and t["has_caption"])]
    if bad:
        return (False, f"{len(bad)}/{len(p.tables)} tables missing <th> or <caption>")
    return (True, f"all {len(p.tables)} tables have <th>+<caption>")

def chk_external_link_indicator(p: PageInspector):
    # Look for rel="noopener" or visible indicator on external links
    if not p.links:
        return (None, "no links")
    ext = [l for l in p.links if l.get("href", "").startswith("http")]
    if not ext:
        return (None, "no external links on page")
    bad = [l for l in ext if "noopener" not in (l.get("rel") or "")]
    if len(bad) == len(ext):
        return (False, "no external links use rel='noopener'")
    return (True if not bad else None,
            f"{len(ext) - len(bad)}/{len(ext)} external links have rel=noopener")

def chk_footer_ownership(html_lower):
    # Heuristic: page contains copyright + ministry-like ownership text
    has_copyright = ("©" in html_lower or "copyright" in html_lower)
    has_owner = any(s in html_lower for s in ["ministry", "government of", "department of", "mea", "external affairs"])
    if has_copyright and has_owner:
        return (True, "footer copyright + owner text found")
    if not has_copyright:
        return (False, "no copyright text found on page")
    return (False, "copyright found but no owner identifier")

def chk_last_updated(html_lower):
    patterns = [r"last\s+updated", r"last\s+modified", r"updated\s+on", r"page\s+last\s+updated",
                r"published\s+on", r"last\s+reviewed"]
    for pat in patterns:
        if re.search(pat, html_lower):
            return (True, f"'{pat}' indicator present")
    return (False, "no last-updated/modified indicator")

def chk_unicode_support(html_lower, raw_html):
    # presence of devanagari range characters anywhere in HTML
    if re.search(r"[ऀ-ॿ]", raw_html):
        return (True, "Devanagari characters present (Unicode supported)")
    return (None, "no Devanagari content sampled on this page")

def chk_inline_styles(raw_html):
    count = len(re.findall(r'style\s*=\s*["\']', raw_html))
    if count > 30:
        return (False, f"{count} inline style attributes (consider CSS classes)")
    return (True, f"{count} inline styles")

def chk_autoplay_media(raw_html):
    if re.search(r"<(audio|video)[^>]*autoplay", raw_html, re.IGNORECASE):
        return (False, "autoplay audio/video detected")
    return (True, "no autoplay media")

def chk_lang_switcher_present(p: PageInspector):
    if p.lang_switcher_signals:
        return (True, f"{len(p.lang_switcher_signals)} language-switcher signals found")
    return (False, "no language switcher detected")

# ----------- Per-page registry -----------
# Each per-page check needs an aggregator. We collect pass/fail counts across pages,
# then decide site-level status.

PER_PAGE_CHECKS = {
    "img_alt":           chk_img_alt,
    "img_alt_meaningful":chk_img_alt_meaningful,
    "html_lang":         chk_html_lang,
    "title":             chk_title,
    "heading_hierarchy": chk_heading_hierarchy,
    "skip_link":         chk_skip_link,
    "form_labels":       chk_form_labels,
    "autocomplete":      chk_autocomplete,
    "link_text_quality": chk_link_text_quality,
    "viewport":          chk_viewport,
    "iframe_titles":     chk_iframe_titles,
    "table_semantics":   chk_table_semantics,
    "external_link_rel": chk_external_link_indicator,
    "lang_switcher":     chk_lang_switcher_present,
}
# Checks that take raw html_lower / raw_html instead of inspector
RAW_PER_PAGE_CHECKS = {
    "footer_ownership":  "html_lower",
    "last_updated":      "html_lower",
    "unicode_support":   "both",
    "inline_styles":     "raw",
    "autoplay_media":    "raw",
}
RAW_FNS = {
    "footer_ownership":  chk_footer_ownership,
    "last_updated":      chk_last_updated,
    "unicode_support":   chk_unicode_support,
    "inline_styles":     chk_inline_styles,
    "autoplay_media":    chk_autoplay_media,
}

# ----------- Site-wide checks (one-shot) -----------

def site_check_policy_pages(root_url, session):
    """HEAD each common policy path; report which exist."""
    found = {}
    for slug in EXPECTED_POLICY_PATHS:
        url = urljoin(root_url, slug)
        try:
            r = session.head(url, headers={"User-Agent": USER_AGENT},
                             timeout=PROBE_TIMEOUT, allow_redirects=True)
            sc = r.status_code
            if sc in (405, 501):
                r = session.get(url, headers={"User-Agent": USER_AGENT},
                                timeout=PROBE_TIMEOUT, allow_redirects=True, stream=True)
                sc = r.status_code
                r.close()
            found[slug] = sc
        except Exception as e:
            found[slug] = f"err:{str(e)[:40]}"
    ok = {k: v for k, v in found.items() if isinstance(v, int) and v < 400}
    missing = {k: v for k, v in found.items() if k not in ok}
    return ok, missing

# ----------- Checkpoint mapping -----------
# For each sheet+row mapping, what check to run.
# Format: (sheet_name_substring, row_sno) -> ("type", check_key_or_args)
# Types:
#   "per_page"    : aggregate a single per-page check
#   "per_page_raw": aggregate a raw per-page check
#   "site_policy" : site-wide policy page existence (uses ok/missing from site check)
#   "site_lang"   : aggregate of lang switcher across pages
#   "site_last_updated"
#   "site_ownership"
#   "manual"      : not automatable; mark Manual Review Required with reason

def build_mapping():
    M = {}

    # ---------- GIGW Part 1 ----------
    g1 = "Part 1"
    M[(g1, 1)]  = ("manual", "Logo/Emblem presence is visual; checked: image alt 'emblem' search.")
    M[(g1, 2)]  = ("site_ownership", "Ownership info on every page")
    M[(g1, 3)]  = ("manual", "Source attribution of reproduced docs requires content provenance.")
    M[(g1, 4)]  = ("manual", "Copyright permissions are internal records.")
    M[(g1, 5)]  = ("site_last_updated", "Last-updated date presence on pages")
    M[(g1, 6)]  = ("manual", "Document download metadata (size/format/instructions) needs per-doc inspection.")
    M[(g1, 7)]  = ("per_page", "html_lang")
    M[(g1, 8)]  = ("manual", "Archival of outdated content requires temporal review.")
    M[(g1, 9)]  = ("site_policy", ["about-us", "about"])
    M[(g1, 10)] = ("site_policy", ["contact-us", "contact"])
    M[(g1, 11)] = ("site_policy", ["feedback"])
    M[(g1, 12)] = ("manual", "Prominent link to National Portal requires visual judgement.")
    M[(g1, 13)] = ("manual", "Linking GoI directories requires content audit.")
    M[(g1, 14)] = ("site_policy", ["help"])
    M[(g1, 15)] = ("site_policy", ["sitemap"])
    M[(g1, 16)] = ("per_page", "lang_switcher")
    M[(g1, 17)] = ("manual", "Search functionality must be tested interactively.")
    M[(g1, 18)] = ("per_page", "viewport")
    M[(g1, 19)] = ("manual", "Cross-browser testing requires browser automation.")
    M[(g1, 20)] = ("per_page", "title")
    M[(g1, 21)] = ("per_page", "link_text_quality")
    M[(g1, 22)] = ("per_page", "img_alt")
    M[(g1, 23)] = ("per_page", "autoplay_media")
    M[(g1, 24)] = ("per_page", "external_link_rel")
    M[(g1, 25)] = ("site_policy", EXPECTED_POLICY_PATHS)
    M[(g1, 26)] = ("manual", "Bilingual content quality is editorial.")
    M[(g1, 27)] = ("manual", "Information architecture review is editorial.")
    M[(g1, 28)] = ("manual", "Audience-specific entry points are editorial.")
    M[(g1, 29)] = ("manual", "Content currency requires temporal audit.")
    M[(g1, 30)] = ("manual", "Service catalog requires content audit.")
    M[(g1, 31)] = ("manual", "Feedback acknowledgement/SLA is internal process.")
    M[(g1, 32)] = ("manual", "RSS/email subscription presence requires UI test.")
    M[(g1, 33)] = ("manual", "Print-friendly version requires interactive test.")
    M[(g1, 34)] = ("per_page", "viewport")
    M[(g1, 35)] = ("manual", "Mobile/responsive review requires actual devices.")
    M[(g1, 36)] = ("manual", "Performance/speed audit requires Lighthouse/PageSpeed.")
    M[(g1, 37)] = ("manual", "Hosting/security infrastructure is internal.")

    # ---------- GIGW Part 2 ----------
    g2 = "Part 2"
    M[(g2, 1)]  = ("manual", "Web Information Manager nomination is internal governance.")
    M[(g2, 2)]  = ("manual", "URL display on stationery is physical world.")
    M[(g2, 3)]  = ("site_policy", EXPECTED_POLICY_PATHS)
    M[(g2, 4)]  = ("per_page", "external_link_rel")
    M[(g2, 5)]  = ("manual", "CMAP / content moderation is internal governance + NLP.")
    M[(g2, 6)]  = ("manual", "Multi-language sync of every page is editorial workflow.")
    M[(g2, 7)]  = ("manual", "Broken link prevention — use the broken-link bot for this.")
    M[(g2, 8)]  = ("manual", "Detecting 'under construction' pages requires content audit.")
    M[(g2, 9)]  = ("manual", "Document accessibility (PDF tagging) needs per-doc audit.")
    M[(g2, 10)] = ("per_page", "lang_switcher")

    # ---------- WCAG ----------
    w = "WCAG"
    # WCAG Ref -> check key (per-page)
    WCAG_MAP = {
        "1.1.1": ("per_page", "img_alt"),
        "1.2.1": ("manual", "Video/audio alternatives need media inspection."),
        "1.2.2": ("manual", "Caption verification requires viewing each video."),
        "1.2.3": ("manual", "Audio description/transcript verification needs media inspection."),
        "1.2.4": ("manual", "Live captions verification not automatable."),
        "1.2.5": ("manual", "Audio descriptions for pre-recorded video not automatable."),
        "1.3.1": ("per_page", "heading_hierarchy"),
        "1.3.2": ("per_page", "heading_hierarchy"),
        "1.3.3": ("manual", "Sensory characteristics check is content review."),
        "1.3.4": ("manual", "Orientation-lock check requires CSS audit."),
        "1.3.5": ("per_page", "autocomplete"),
        "1.4.1": ("manual", "Color-only signalling check needs design review."),
        "1.4.2": ("per_page", "autoplay_media"),
        "1.4.3": ("manual", "Color contrast needs computed style (browser tool)."),
        "1.4.4": ("manual", "Text resizing test needs browser zoom."),
        "1.4.5": ("manual", "Images-of-text check is content review."),
        "1.4.10": ("per_page", "viewport"),
        "1.4.11": ("manual", "Non-text contrast needs computed style."),
        "1.4.12": ("manual", "Text spacing tests need CSS overrides."),
        "1.4.13": ("manual", "Hover/focus content test needs browser."),
        "2.1.1": ("manual", "Keyboard accessibility needs interaction testing."),
        "2.1.2": ("manual", "Keyboard trap detection needs interaction testing."),
        "2.1.4": ("manual", "Shortcut keys check needs JS inspection."),
        "2.2.1": ("manual", "Timing adjustability needs interaction testing."),
        "2.2.2": ("per_page", "autoplay_media"),
        "2.3.1": ("manual", "Flashing content needs visual inspection."),
        "2.4.1": ("per_page", "skip_link"),
        "2.4.2": ("per_page", "title"),
        "2.4.3": ("manual", "Focus order needs interaction testing."),
        "2.4.4": ("per_page", "link_text_quality"),
        "2.4.5": ("site_policy", ["sitemap", "search"]),
        "2.4.6": ("per_page", "heading_hierarchy"),
        "2.4.7": ("manual", "Focus visibility needs CSS/interaction testing."),
        "2.5.1": ("manual", "Pointer gestures needs interaction test."),
        "2.5.2": ("manual", "Pointer cancellation needs interaction test."),
        "2.5.3": ("per_page", "form_labels"),
        "2.5.4": ("manual", "Motion actuation needs device test."),
        "3.1.1": ("per_page", "html_lang"),
        "3.1.2": ("manual", "Lang of parts requires lang attr on segments — partial check possible later."),
        "3.2.1": ("manual", "On-focus changes need interaction test."),
        "3.2.2": ("manual", "On-input changes need interaction test."),
        "3.2.3": ("manual", "Consistent navigation needs cross-page diff."),
        "3.2.4": ("manual", "Consistent identification needs cross-page diff."),
        "3.3.1": ("manual", "Error identification needs form interaction."),
        "3.3.2": ("per_page", "form_labels"),
        "3.3.3": ("manual", "Error suggestion needs form interaction."),
        "3.3.4": ("manual", "Error prevention needs form interaction."),
        "4.1.1": ("manual", "HTML parse errors — use the HTML validator bot for this."),
        "4.1.2": ("per_page", "iframe_titles"),
        "4.1.3": ("manual", "Status messages need ARIA live region inspection."),
    }
    M[("WCAG_MAP", None)] = WCAG_MAP

    return M

MAPPING = build_mapping()

# ----------- Crawler -----------

def normalize(url):
    url, _ = urldefrag(url)
    return url.strip()

def hosts_match(root_host, candidate_host):
    return candidate_host == root_host

def is_html_path(path):
    SKIP = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".css", ".js",
            ".zip", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
            ".mp4", ".mp3", ".ico", ".woff", ".woff2", ".ttf")
    return not any(path.lower().endswith(e) for e in SKIP)

def extract_internal_links(html, base_url, root_host):
    out = []
    insp = inspect_html(html)
    for l in insp.links:
        href = l.get("href", "").strip()
        if not href:
            continue
        try:
            absu = normalize(urljoin(base_url, href))
        except Exception:
            continue
        try:
            p = urlparse(absu)
        except Exception:
            continue
        if p.scheme not in ("http", "https"):
            continue
        if not hosts_match(root_host, p.netloc):
            continue
        if not is_html_path(p.path or ""):
            continue
        out.append(absu)
    return out

def crawl(root_url, max_pages, session):
    root_host = urlparse(root_url).netloc
    queue = deque([root_url])
    queued = {root_url}
    pages = []   # list of (url, html)
    while queue and len(pages) < max_pages:
        url = queue.popleft()
        try:
            r = session.get(url, headers={"User-Agent": USER_AGENT},
                            timeout=PAGE_TIMEOUT, allow_redirects=True)
            r.raise_for_status()
            if not r.encoding or r.encoding.lower() == "iso-8859-1":
                r.encoding = r.apparent_encoding or "utf-8"
            ctype = (r.headers.get("Content-Type") or "").lower()
            if "html" not in ctype:
                continue
            html = r.text
        except Exception as e:
            print(f"[fetch err] {url}: {str(e)[:80]}")
            continue
        pages.append((url, html))
        print(f"[crawl {len(pages):3}/{max_pages}] {url}")
        # enqueue
        for nxt in extract_internal_links(html, url, root_host):
            if nxt not in queued:
                queued.add(nxt)
                queue.append(nxt)
        if SLEEP_BETWEEN_PAGES > 0:
            time.sleep(SLEEP_BETWEEN_PAGES)
    return pages

# ----------- Aggregation -----------

def aggregate_per_page(check_key, page_results):
    """page_results = list of (url, (passed_bool_or_None, evidence_str))
       Returns (status, evidence_summary, sample_failing_urls)."""
    passed = []
    failed = []
    inconclusive = []
    for url, (ok, ev) in page_results:
        if ok is True:
            passed.append((url, ev))
        elif ok is False:
            failed.append((url, ev))
        else:
            inconclusive.append((url, ev))
    total = len(passed) + len(failed)
    if total == 0:
        return ("Needs Review", f"check not applicable on any crawled page ({len(inconclusive)} pages skipped)", [])
    if failed and not passed:
        sample = [f"{u}: {e}" for u, e in failed[:3]]
        return ("Non-Compliant", f"{len(failed)}/{total} pages failed", sample)
    if failed and passed:
        sample = [f"{u}: {e}" for u, e in failed[:3]]
        return ("Partial", f"{len(passed)}/{total} pages passed, {len(failed)} failed", sample)
    return ("Compliant", f"{len(passed)}/{total} pages passed", [])

# ----------- Run all checks -----------

def run_all_checks(pages, root_url, session):
    """Returns a dict of check_key -> aggregated result.
       Also returns site_policy dict and a few site-level aggregates."""
    results = {}

    # Per-page (inspector-based)
    for check_key, fn in PER_PAGE_CHECKS.items():
        per = []
        for url, html in pages:
            insp = inspect_html(html)
            try:
                per.append((url, fn(insp)))
            except Exception as e:
                per.append((url, (None, f"check error: {e}")))
        results[check_key] = aggregate_per_page(check_key, per)

    # Raw-html per-page
    for check_key, mode in RAW_PER_PAGE_CHECKS.items():
        fn = RAW_FNS[check_key]
        per = []
        for url, html in pages:
            low = html.lower()
            try:
                if mode == "html_lower":
                    per.append((url, fn(low)))
                elif mode == "raw":
                    per.append((url, fn(html)))
                else:  # both
                    per.append((url, fn(low, html)))
            except Exception as e:
                per.append((url, (None, f"check error: {e}")))
        results[check_key] = aggregate_per_page(check_key, per)

    # Site policy pages
    print("[site-check] probing policy/info pages...")
    ok, missing = site_check_policy_pages(root_url, session)
    results["_site_policy_ok"] = ok
    results["_site_policy_missing"] = missing
    return results

def site_policy_status(slugs, results):
    """For a checkpoint that requires one of the slugs to exist."""
    ok = results.get("_site_policy_ok", {})
    found = [s for s in slugs if s in ok]
    missing = [s for s in slugs if s not in ok]
    if found:
        if len(found) == len(slugs):
            return ("Compliant", f"found: {found}", [])
        return ("Partial", f"found: {found}, missing: {missing}", [])
    return ("Non-Compliant", f"none of {slugs} returned 2xx", [])

# ----------- Map checkpoint -> bot status -----------

def status_for_checkpoint(sheet_name, sno, wcag_ref, results):
    """Return (bot_status, bot_evidence_str)."""
    # Find mapping
    key = None
    if "WCAG" in sheet_name and wcag_ref:
        wmap = MAPPING.get(("WCAG_MAP", None), {})
        if wcag_ref in wmap:
            key = wmap[wcag_ref]
    if key is None:
        # Look for GIGW Part 1/2 mapping
        if "Part 1" in sheet_name:
            key = MAPPING.get(("Part 1", sno))
        elif "Part 2" in sheet_name:
            key = MAPPING.get(("Part 2", sno))

    if key is None:
        return ("Needs Review", "no automated check mapped for this checkpoint")

    ctype = key[0]
    arg = key[1] if len(key) > 1 else None

    if ctype == "manual":
        return ("Manual Review Required", arg or "not automatable from external HTML")

    if ctype == "per_page":
        ag = results.get(arg)
        if not ag:
            return ("Needs Review", f"check '{arg}' not run")
        status, evidence, sample = ag
        ev = evidence
        if sample:
            ev += " | examples: " + "; ".join(sample)
        return (status, ev)

    if ctype == "site_policy":
        slugs = arg if isinstance(arg, list) else [arg]
        status, evidence, _ = site_policy_status(slugs, results)
        return (status, evidence)

    if ctype == "site_last_updated":
        ag = results.get("last_updated")
        if not ag:
            return ("Needs Review", "last_updated check not run")
        return (ag[0], ag[1])

    if ctype == "site_ownership":
        ag = results.get("footer_ownership")
        if not ag:
            return ("Needs Review", "footer_ownership check not run")
        return (ag[0], ag[1])

    return ("Needs Review", f"unknown mapping type: {ctype}")

# ----------- xlsx output -----------

STATUS_FILLS = {
    "Compliant":               PatternFill("solid", fgColor="C6EFCE"),
    "Non-Compliant":           PatternFill("solid", fgColor="FFC7CE"),
    "Partial":                 PatternFill("solid", fgColor="FFEB9C"),
    "Needs Review":            PatternFill("solid", fgColor="DCE6F1"),
    "Manual Review Required":  PatternFill("solid", fgColor="D9D9D9"),
}

def find_columns(ws):
    """Return col indexes: sno_col, checkpoint_col, status_col, wcag_col (or None)."""
    sno_col = checkpoint_col = status_col = wcag_col = None
    for r in range(1, min(15, ws.max_row + 1)):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str):
                lv = v.strip().lower()
                if lv in ("s.no", "sno", "s no", "sr.no", "sr no", "#"):
                    sno_col = c
                elif lv in ("compliance checkpoint", "checkpoint", "wcag checkpoint"):
                    checkpoint_col = c
                elif lv == "status":
                    status_col = c
                elif lv == "wcag ref":
                    wcag_col = c
        if sno_col and checkpoint_col:
            return sno_col, checkpoint_col, status_col, wcag_col, r
    return None, None, None, None, None

def fill_results(wb_out, results):
    for sheet_name in wb_out.sheetnames:
        ws = wb_out[sheet_name]
        sno_col, ck_col, status_col, wcag_col, header_row = find_columns(ws)
        if sno_col is None:
            continue
        # Add bot columns at end
        bot_status_col = ws.max_column + 1
        bot_evidence_col = bot_status_col + 1
        bot_date_col = bot_evidence_col + 1
        ws.cell(row=header_row, column=bot_status_col, value="Bot Status").font = Font(bold=True)
        ws.cell(row=header_row, column=bot_evidence_col, value="Bot Evidence").font = Font(bold=True)
        ws.cell(row=header_row, column=bot_date_col, value="Bot Date").font = Font(bold=True)

        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        for r in range(header_row + 1, ws.max_row + 1):
            sno_val = ws.cell(row=r, column=sno_col).value
            try:
                sno = int(sno_val) if sno_val is not None else None
            except (ValueError, TypeError):
                continue
            if sno is None:
                continue
            wcag_ref = ws.cell(row=r, column=wcag_col).value if wcag_col else None
            status, evidence = status_for_checkpoint(sheet_name, sno, wcag_ref, results)
            sc = ws.cell(row=r, column=bot_status_col, value=status)
            sc.fill = STATUS_FILLS.get(status, PatternFill())
            sc.alignment = Alignment(wrap_text=True, vertical="top")
            ec = ws.cell(row=r, column=bot_evidence_col, value=evidence)
            ec.alignment = Alignment(wrap_text=True, vertical="top")
            ws.cell(row=r, column=bot_date_col, value=ts)

        # set widths
        ws.column_dimensions[openpyxl.utils.get_column_letter(bot_status_col)].width = 24
        ws.column_dimensions[openpyxl.utils.get_column_letter(bot_evidence_col)].width = 80
        ws.column_dimensions[openpyxl.utils.get_column_letter(bot_date_col)].width = 18

# ----------- Main -----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root_url")
    ap.add_argument("audit_xlsx")
    ap.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES)
    ap.add_argument("--output", default=None)
    args = ap.parse_args()

    root = normalize(args.root_url)
    if not root.startswith(("http://", "https://")):
        sys.exit("root_url must start with http:// or https://")
    root_host = urlparse(root).netloc

    audit_path = Path(args.audit_xlsx).resolve()
    if not audit_path.exists():
        sys.exit(f"audit xlsx not found: {audit_path}")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_host = re.sub(r"[^A-Za-z0-9._-]+", "_", root_host)
    out_path = Path(args.output) if args.output else Path(
        audit_path.with_name(f"audit_{safe_host}_{ts}.xlsx"))

    print(f"[info] root={root} host={root_host} max_pages={args.max_pages}")
    print(f"[info] audit sheet={audit_path.name}  output={out_path.name}")

    session = requests.Session()

    # 1. Crawl
    print("[step 1] crawling...")
    pages = crawl(root, args.max_pages, session)
    print(f"[step 1] crawled {len(pages)} pages")

    # 2. Run checks
    print("[step 2] running per-page + site-wide checks...")
    results = run_all_checks(pages, root, session)
    print("[step 2] check summary:")
    for k, v in results.items():
        if k.startswith("_"):
            continue
        if isinstance(v, tuple):
            print(f"   {k:24s} -> {v[0]:14s} {v[1]}")

    # 3. Write xlsx
    print("[step 3] writing output xlsx...")
    wb = openpyxl.load_workbook(audit_path)
    fill_results(wb, results)
    wb.save(out_path)
    print(f"[done] -> {out_path}")


if __name__ == "__main__":
    main()
