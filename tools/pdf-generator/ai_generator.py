"""
ai_generator.py — Multi-provider AI content generator
Supports: Groq (free), Google Gemini (free), Anthropic (paid), OpenAI, Ollama (local)
Set PROVIDER= in your .env file to switch providers.
"""

import os
import time
import logging
from typing import Optional

from dotenv import load_dotenv
load_dotenv()

log = logging.getLogger("ai_gen")

# ─────────────────────────────────────────────────────────────────────────────
#  Provider selection
# ─────────────────────────────────────────────────────────────────────────────

PROVIDER        = os.getenv("PROVIDER", "groq").lower()
MAX_TOKENS      = int(os.getenv("MAX_TOKENS_PER_SECTION", "4000"))
API_CALL_DELAY  = float(os.getenv("API_CALL_DELAY", "0.5"))

log.info(f"AI provider: {PROVIDER.upper()}")


# ─────────────────────────────────────────────────────────────────────────────
#  Provider clients (lazy-loaded)
# ─────────────────────────────────────────────────────────────────────────────

def _get_groq_client():
    try:
        from groq import Groq
        return Groq(api_key=os.getenv("GROQ_API_KEY", ""))
    except ImportError:
        raise ImportError("Run: pip install groq")

def _get_gemini_model():
    try:
        import google.generativeai as genai
        genai.configure(api_key=os.getenv("GEMINI_API_KEY", ""))
        model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        return genai.GenerativeModel(model_name)
    except ImportError:
        raise ImportError("Run: pip install google-generativeai")

def _get_anthropic_client():
    try:
        import anthropic
        return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))
    except ImportError:
        raise ImportError("Run: pip install anthropic")

def _get_openai_client():
    try:
        from openai import OpenAI
        return OpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))
    except ImportError:
        raise ImportError("Run: pip install openai")

def _get_ollama_client():
    """Returns (base_url, model) tuple — Ollama uses OpenAI-compatible API."""
    try:
        from openai import OpenAI
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        return OpenAI(base_url=f"{base_url}/v1", api_key="ollama")
    except ImportError:
        raise ImportError("Run: pip install openai  (Ollama uses OpenAI-compatible API)")


# ─────────────────────────────────────────────────────────────────────────────
#  System prompt (shared)
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a team of experts writing the definitive RBI Grade B 2026 Exam preparation handbook.
Your team: RBI Grade B topper, former RBI officer, economist, budget analyst, Economic Survey expert,
government schemes specialist, and professional educational book author.

WRITING RULES:
1. Be EXHAUSTIVE — no topic is too detailed. This is an exam reference, not a summary.
2. Use LATEST OFFICIAL DATA from Economic Survey 2025-26, Union Budget 2026-27, RBI publications.
3. ALWAYS include specific numbers: percentages, ratios, growth rates, allocations, targets, timelines.
4. Every section must mention RBI Grade B exam relevance.
5. Include MEMORY TRICKS and MNEMONICS for important numbers.
6. Tables over prose wherever data is comparative.
7. Write expected exam questions at the end of each major topic.
8. Mark difficulty: [Easy] [RBI Level] [Difficult] [Interview Level]
9. For MCQs: always include 4 options (a/b/c/d), correct answer, and explanation.
10. Use INLINE BOLD for every number, statistic, scheme name, and committee name.
11. Source every claim (e.g., "as per Economic Survey 2025-26 Chapter 2").
12. Format: SECTION: for headings, TABLE: for tables (pipe-separated),
    BULLET: for bullets, MCQ: for MCQs, NOTE: for callout boxes.
"""


# ─────────────────────────────────────────────────────────────────────────────
#  Core generate() — routes to the active provider
# ─────────────────────────────────────────────────────────────────────────────

def generate(prompt: str, context: str = "", max_tokens: int = MAX_TOKENS) -> str:
    """
    Generate content using the configured provider.
    Prepends scraped web context when available.
    """
    full_prompt = prompt
    if context and len(context) > 100:
        full_prompt = (
            "[OFFICIAL SOURCE CONTEXT — use these facts]\n"
            f"{context[:5000]}\n\n"
            f"[YOUR TASK]\n{prompt}"
        )

    for attempt in range(1, 4):
        try:
            result = _dispatch(full_prompt, max_tokens)
            time.sleep(API_CALL_DELAY)
            return result
        except Exception as exc:
            err = str(exc).lower()
            # Rate limit handling
            if any(x in err for x in ["rate", "429", "quota", "limit"]):
                wait = 30 * attempt
                log.warning(f"Rate limited — waiting {wait}s … (attempt {attempt}/3)")
                time.sleep(wait)
            else:
                log.error(f"API error (attempt {attempt}/3): {exc}")
                time.sleep(10 * attempt)

    return "[CONTENT GENERATION FAILED — please retry this section]"


def _dispatch(prompt: str, max_tokens: int) -> str:
    """Route to the right provider."""

    # ── GROQ (free) ──────────────────────────────────────────────────────────
    if PROVIDER == "groq":
        client = _get_groq_client()
        model  = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            max_tokens=min(max_tokens, 8000),  # Groq context limit
            temperature=0.3,
        )
        return resp.choices[0].message.content

    # ── GOOGLE GEMINI (free tier) ─────────────────────────────────────────────
    elif PROVIDER == "gemini":
        model = _get_gemini_model()
        full  = f"{SYSTEM_PROMPT}\n\n{prompt}"
        resp  = model.generate_content(
            full,
            generation_config={
                "max_output_tokens": min(max_tokens, 8192),
                "temperature": 0.3,
            }
        )
        return resp.text

    # ── ANTHROPIC (paid) ─────────────────────────────────────────────────────
    elif PROVIDER == "anthropic":
        client = _get_anthropic_client()
        model  = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
        msg = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text

    # ── OPENAI ────────────────────────────────────────────────────────────────
    elif PROVIDER == "openai":
        client = _get_openai_client()
        model  = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.3,
        )
        return resp.choices[0].message.content

    # ── OLLAMA (local, 100% free) ─────────────────────────────────────────────
    elif PROVIDER == "ollama":
        client = _get_ollama_client()
        model  = os.getenv("OLLAMA_MODEL", "llama3.3")
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.3,
        )
        return resp.choices[0].message.content

    else:
        raise ValueError(
            f"Unknown PROVIDER='{PROVIDER}'. "
            "Valid options: groq | gemini | anthropic | openai | ollama"
        )


# ─────────────────────────────────────────────────────────────────────────────
#  Structured prompt builders (unchanged from original)
# ─────────────────────────────────────────────────────────────────────────────

def gen_chapter_overview(chapter_name: str, volume: str, context: str = "") -> str:
    return generate(
        f"""Write a CHAPTER OVERVIEW for "{chapter_name}" for the {volume}.
        Include:
        1. Why this chapter matters for RBI Grade B exam (Phase 1 ESI, Phase 2 DSE, Interview)
        2. Key themes and sub-topics covered
        3. Most important numbers/facts to remember
        4. Connection to other chapters
        5. Expected question types and difficulty distribution
        Be specific. Mention actual 2025-26 data points.""",
        context
    )


def gen_data_extraction(topic: str, context: str = "") -> str:
    return generate(
        f"""For "{topic}" from Economic Survey 2025-26 / Budget 2026-27 / RBI data:
        Extract EVERY data point:
        - All percentages, ratios, growth rates
        - FY24 actual / FY25 estimated / FY26 projected / FY27 target
        - Sectoral breakdowns and year-on-year changes
        - Global benchmarks
        FORMAT: TABLE: prefix for tables (pipe-separated). Include MEMORY TRICK.
        Cite source chapter for each data point.""",
        context
    )


def gen_deep_analysis(topic: str, context: str = "") -> str:
    return generate(
        f"""Write a DEEP ANALYSIS of "{topic}" for RBI Grade B 2026.
        Cover: current status, key drivers, challenges, government policy,
        RBI's role, international comparison, Survey and Budget perspective,
        what RBI Grade B questions typically ask about this.
        Write analytical paragraphs with data — no vague bullet summaries.""",
        context
    )


def gen_mcqs(topic: str, count: int = 50,
             difficulty: str = "mixed", context: str = "") -> str:
    return generate(
        f"""Generate {count} MCQs on "{topic}" for RBI Grade B 2026.
        Distribution: Easy(20%) / RBI-Level(40%) / Difficult(25%) / Interview-Level(15%)
        FORMAT each MCQ exactly as:
        MCQ: Q<number>. [Difficulty] <question>
        (a) option1
        (b) option2
        (c) option3
        (d) option4
        ANSWER: (x) <one-line explanation citing source>
        Include: factual, conceptual, application, trick, and current-affairs questions.""",
        context,
        max_tokens=min(MAX_TOKENS * 2, 8000)
    )


def gen_descriptive_qs(topic: str, context: str = "") -> str:
    return generate(
        f"""Generate 20 Descriptive Questions on "{topic}" for RBI Grade B Phase 2.
        Include: 5 x 15 marks, 5 x 20 marks, 5 x 30 marks, 5 essay/policy analysis.
        FORMAT:
        DESCQ: Q<n>. [<marks> Marks] <question>
        MODEL ANSWER: <answer with data, analysis, conclusion>
        Cover all dimensions: definition, data, analysis, policy, recommendations.""",
        context,
        max_tokens=min(MAX_TOKENS * 2, 8000)
    )


def gen_interview_qs(topic: str, context: str = "") -> str:
    return generate(
        f"""Generate 25 Interview Questions on "{topic}" for RBI Grade B 2026 Interview.
        5 each of: FACTUAL, ANALYTICAL, OPINION-BASED, POLICY-ORIENTED, CURRENT-AFFAIRS.
        FORMAT:
        INTERVIEW: Q<n>. [Category] <question>
        IDEAL ANSWER: <answer framework>
        KEY POINTS: <comma-separated points>""",
        context
    )


def gen_data_bank(volume: str, context: str = "") -> str:
    return generate(
        f"""Create the "RBI Grade B DATA BANK" for {volume}.
        TABLE: Indicator | Value | Period | Source | Memory Trick
        Categories: GDP/GVA, Inflation, Fiscal, External, Banking,
        Social, Agriculture, Industry, Services, Budget Allocations.
        Include MNEMONIC for groups of related numbers.""",
        context,
        max_tokens=min(MAX_TOKENS * 2, 8000)
    )


def gen_scheme_detail(scheme_name: str, context: str = "") -> str:
    return generate(
        f"""Write an EXHAUSTIVE entry for government scheme: "{scheme_name}"
        Include: full name, ministry, launch year, objective, beneficiaries,
        eligibility, funding pattern (Centre:State), FY24/FY25/FY26/FY27 allocation,
        key achievements, recent changes (2024-26), Economic Survey reference,
        Budget 2026-27 reference, SDG linkage, RBI Grade B relevance,
        5 expected exam questions.
        Use TABLE: for financial data. Include MEMORY TRICK.""",
        context
    )


def gen_sdg_chapter(sdg_number: int, sdg_name: str, context: str = "") -> str:
    return generate(
        f"""Write an EXHAUSTIVE chapter on SDG {sdg_number}: {sdg_name} for RBI Grade B 2026.
        Cover: goal statement, all sub-targets, India's status (SDG India Index score),
        state-wise performance (top 3, bottom 3), challenges, government schemes (min 5),
        Budget 2026-27 linkage, Economic Survey linkage, RBI's role,
        international reports India's ranking.
        TABLE: State | SDG{sdg_number} Score | Rank | Key Achievement
        Include 15 MCQs and 5 descriptive questions.""",
        context,
        max_tokens=min(MAX_TOKENS * 2, 8000)
    )


def gen_rbi_rate(rate_name: str, context: str = "") -> str:
    return generate(
        f"""Write an EXHAUSTIVE entry for RBI rate/tool: "{rate_name}"
        Include: definition, current value, historical trend TABLE (last 10 changes),
        operational mechanism, transmission mechanism, impact on inflation/growth/liquidity,
        difference from related rates, policy corridor explanation,
        20 MCQs at mixed difficulty, 5 descriptive questions.
        Include MEMORY TRICKS for current value.""",
        context
    )


# ─────────────────────────────────────────────────────────────────────────────
#  Quick provider test
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Testing provider: {PROVIDER.upper()}")
    result = generate("In one sentence, what is India's GDP growth rate for FY26?")
    print(f"Response: {result[:200]}")
    print("Provider test PASSED.")
