"""
run_all.py — MASTER RUNNER for RBI Grade B 2026 Handbook Generator
============================================================
Usage:
    python run_all.py                    # Generate all 6 PDFs (5 volumes + revision)
    python run_all.py --volumes 1 2 3    # Generate specific volumes only
    python run_all.py --skip-scrape      # Skip web scraping (faster, uses no web context)
    python run_all.py --volume 3         # Single volume

Prerequisites:
    pip install -r requirements.txt
    cp .env.example .env
    # Edit .env and add your ANTHROPIC_API_KEY

Runtime estimates (claude-opus-4-6):
    Volume 1 (Economic Survey): ~4-6 hours
    Volume 2 (Budget):          ~4-6 hours
    Volume 3 (RBI):             ~6-8 hours
    Volume 4 (SDGs):            ~3-4 hours
    Volume 5 (Schemes):         ~8-10 hours
    Revision Volume:            ~2-3 hours
    TOTAL:                      ~27-37 hours (run overnight in batches)

Cost estimate (claude-opus-4-6 at ~$15/M tokens):
    Approx $80-120 for all volumes (can reduce with claude-sonnet-4-6 at ~$20-40)
"""

import argparse
import logging
import sys
import time
from pathlib import Path
from datetime import datetime

# ── Fix Windows console encoding (must happen before any print/log) ────────
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from config import OUTPUT_DIR

# ── Logging setup ──────────────────────────────────────────────────────────
log_file = OUTPUT_DIR / f"generation_log_{datetime.now():%Y%m%d_%H%M%S}.txt"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_file, encoding="utf-8"),
    ]
)
log = logging.getLogger("main")


def validate_env():
    """Check prerequisites before starting."""
    import os
    provider = os.getenv("PROVIDER", "groq").lower()

    # ── Check the right API key for the selected provider ──────────────────
    key_map = {
        "groq":      ("GROQ_API_KEY",      "gsk_...",    "https://console.groq.com"),
        "gemini":    ("GEMINI_API_KEY",     "AIza...",    "https://aistudio.google.com"),
        "anthropic": ("ANTHROPIC_API_KEY",  "sk-ant-...", "https://console.anthropic.com"),
        "openai":    ("OPENAI_API_KEY",     "sk-...",     "https://platform.openai.com"),
        "ollama":    (None, None, "http://localhost:11434"),
    }

    if provider not in key_map:
        log.error(f"Unknown PROVIDER='{provider}' in .env")
        log.error("Valid options: groq | gemini | anthropic | openai | ollama")
        sys.exit(1)

    env_var, placeholder, signup_url = key_map[provider]

    if provider == "ollama":
        log.info("Provider: OLLAMA (local) — no API key needed.")
    else:
        api_key = os.getenv(env_var, "")
        if not api_key or api_key == placeholder or api_key.endswith("..."):
            log.error(f"Provider is '{provider.upper()}' but {env_var} is not set in .env!")
            log.error(f"  1. Open your .env file")
            log.error(f"  2. Set:  {env_var}=<your key>")
            log.error(f"  3. Get a free key at: {signup_url}")
            sys.exit(1)
        log.info(f"Provider: {provider.upper()} | Key: {env_var} = {api_key[:8]}...")

    # ── Check core dependencies ─────────────────────────────────────────────
    try:
        import reportlab
        import requests
        import bs4
    except ImportError as e:
        log.error(f"Missing dependency: {e}")
        log.error("Run: pip install reportlab requests beautifulsoup4 tqdm python-dotenv lxml")
        sys.exit(1)

    # ── Check provider-specific package ────────────────────────────────────
    pkg_map = {
        "groq":      "groq",
        "gemini":    "google.generativeai",
        "anthropic": "anthropic",
        "openai":    "openai",
        "ollama":    "openai",
    }
    try:
        __import__(pkg_map[provider])
    except ImportError:
        install_map = {
            "groq": "groq", "gemini": "google-generativeai",
            "anthropic": "anthropic", "openai": "openai", "ollama": "openai",
        }
        log.error(f"Missing package for {provider}. Run:")
        log.error(f"  py -m pip install {install_map[provider]}")
        sys.exit(1)

    log.info("All dependencies found.")
    log.info(f"Output directory: {OUTPUT_DIR.absolute()}")


def run_volume(vol_num: int, context: str, results: dict):
    """Run a single volume generator."""
    start = time.time()
    log.info(f"\n{'='*60}")
    log.info(f"  Starting Volume {vol_num}")
    log.info(f"{'='*60}")

    try:
        if vol_num == 1:
            from vol1_economic_survey import build_vol1
            path = build_vol1(context)
        elif vol_num == 2:
            from vol2_budget import build_vol2
            path = build_vol2(context)
        elif vol_num == 3:
            from vol3_rbi import build_vol3
            path = build_vol3(context)
        elif vol_num == 4:
            from vol4_sdg import build_vol4
            path = build_vol4(context)
        elif vol_num == 5:
            from vol5_schemes import build_vol5
            path = build_vol5(context)
        elif vol_num == 6:
            from vol_final_revision import build_revision
            all_context = " ".join(results.get(v, {}).get("context", "") for v in range(1, 6))
            path = build_revision(all_context)
        else:
            log.error(f"Unknown volume number: {vol_num}")
            return

        elapsed = time.time() - start
        results[vol_num] = {"status": "success", "path": path,
                            "elapsed": elapsed}
        log.info(f"✅  Volume {vol_num} completed in {elapsed/60:.1f} minutes → {path}")

    except Exception as exc:
        elapsed = time.time() - start
        log.error(f"❌  Volume {vol_num} FAILED after {elapsed/60:.1f} minutes: {exc}",
                  exc_info=True)
        results[vol_num] = {"status": "failed", "error": str(exc),
                            "elapsed": elapsed}


def print_summary(results: dict):
    """Print final generation summary."""
    log.info(f"\n{'='*60}")
    log.info("  GENERATION SUMMARY")
    log.info(f"{'='*60}")

    total_time = sum(r.get("elapsed", 0) for r in results.values())
    success = sum(1 for r in results.values() if r.get("status") == "success")

    for vol_num, r in sorted(results.items()):
        status = "✅" if r.get("status") == "success" else "❌"
        elapsed = r.get("elapsed", 0)
        path = r.get("path", r.get("error", "—"))
        log.info(f"  {status}  Vol {vol_num}  [{elapsed/60:.1f} min]  {path}")

    log.info(f"\n  {success}/{len(results)} volumes generated successfully")
    log.info(f"  Total time: {total_time/3600:.1f} hours")
    log.info(f"  Output folder: {OUTPUT_DIR.absolute()}")
    log.info(f"  Log file: {log_file}")


def main():
    parser = argparse.ArgumentParser(
        description="RBI Grade B 2026 Handbook Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "--volumes", nargs="+", type=int,
        choices=[1, 2, 3, 4, 5, 6], default=[1, 2, 3, 4, 5, 6],
        help="Volume numbers to generate (default: all). 6 = Revision volume."
    )
    parser.add_argument(
        "--volume", type=int, choices=[1, 2, 3, 4, 5, 6],
        help="Shortcut: generate a single volume."
    )
    parser.add_argument(
        "--skip-scrape", action="store_true",
        help="Skip web scraping (faster but no live context)."
    )
    parser.add_argument(
        "--model", type=str,
        help="Override Claude model (e.g., claude-sonnet-4-6 for faster/cheaper)."
    )
    args = parser.parse_args()

    # Apply overrides
    if args.model:
        import config
        config.CLAUDE_MODEL = args.model
        import ai_generator
        ai_generator.client = __import__("anthropic").Anthropic(
            api_key=ANTHROPIC_API_KEY
        )
        log.info(f"Model overridden to: {args.model}")

    validate_env()

    volumes_to_run = [args.volume] if args.volume else args.volumes

    log.info(f"\n🚀  RBI Grade B 2026 Handbook Generator")
    log.info(f"   Volumes to generate: {volumes_to_run}")
    log.info(f"   Estimated time: {len(volumes_to_run) * 5:.0f}-{len(volumes_to_run) * 8:.0f} hours")
    log.info(f"   Tip: Run overnight or in batches.\n")

    # ── Gather web context ─────────────────────────────────────────────────
    context_map = {v: "" for v in range(1, 7)}

    if not args.skip_scrape:
        log.info("🌐  Step 1/2: Gathering web context from official sources …")
        try:
            from scraper import gather_all_context
            ctx = gather_all_context()
            context_map[1] = ctx.get("vol1", "")
            context_map[2] = ctx.get("vol2", "")
            context_map[3] = ctx.get("vol3", "")
            context_map[4] = ctx.get("vol4", "")
            context_map[5] = ctx.get("vol5", "")
            log.info("✅  Web context gathered.\n")
        except Exception as e:
            log.warning(f"⚠️  Web scraping failed ({e}). Proceeding without live context.")
    else:
        log.info("⚡  Skipping web scrape (--skip-scrape flag set).\n")

    # ── Generate volumes ───────────────────────────────────────────────────
    log.info(f"📚  Step 2/2: Generating {len(volumes_to_run)} volume(s) …")
    results = {}
    overall_start = time.time()

    for vol_num in volumes_to_run:
        context = context_map.get(vol_num, "")
        run_volume(vol_num, context, results)

        # Save checkpoint after each volume
        with open(OUTPUT_DIR / "progress.txt", "a") as f:
            r = results[vol_num]
            f.write(f"Vol {vol_num}: {r.get('status')} | "
                    f"{r.get('path', r.get('error'))} | "
                    f"{r.get('elapsed', 0)/60:.1f} min\n")

    overall_elapsed = time.time() - overall_start
    print_summary(results)

    if all(r.get("status") == "success" for r in results.values()):
        log.info("\n🎉  All volumes generated successfully!")
        log.info(f"   Open your PDF files in: {OUTPUT_DIR.absolute()}")
    else:
        failed = [v for v, r in results.items() if r.get("status") != "success"]
        log.warning(f"\n⚠️  {len(failed)} volume(s) failed: {failed}")
        log.warning("   Check the log file for details and re-run failed volumes with --volume <n>")

    return 0 if not any(r.get("status") == "failed" for r in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
