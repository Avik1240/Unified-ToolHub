"""
vol4_sdg.py — Volume 4: SDG Master Handbook
All 17 SDGs with India status, NITI Index, schemes, Budget/Survey linkage, MCQs.
"""

import logging
from tqdm import tqdm

from config import VOLUMES, OUTPUT_DIR
from pdf_builder import HandbookBuilder
from ai_generator import generate, gen_mcqs, gen_descriptive_qs, gen_interview_qs, gen_sdg_chapter
from vol1_economic_survey import render_text

log = logging.getLogger("vol4")

SDGS = [
    (1,  "No Poverty"),
    (2,  "Zero Hunger"),
    (3,  "Good Health and Well-Being"),
    (4,  "Quality Education"),
    (5,  "Gender Equality"),
    (6,  "Clean Water and Sanitation"),
    (7,  "Affordable and Clean Energy"),
    (8,  "Decent Work and Economic Growth"),
    (9,  "Industry, Innovation and Infrastructure"),
    (10, "Reduced Inequalities"),
    (11, "Sustainable Cities and Communities"),
    (12, "Responsible Consumption and Production"),
    (13, "Climate Action"),
    (14, "Life Below Water"),
    (15, "Life on Land"),
    (16, "Peace, Justice and Strong Institutions"),
    (17, "Partnerships for the Goals"),
]


def build_vol4(context: str = ""):
    vol_info = VOLUMES[4].copy()
    vol_info["vol_num"] = 4
    filepath = str(OUTPUT_DIR / vol_info["filename"])

    log.info(f"📙  Building {vol_info['title']} → {filepath}")
    hb = HandbookBuilder(vol_info, filepath)
    hb.cover()

    # ── Preface
    def preface(b):
        b.p(
            "India adopted the <b>2030 Agenda for Sustainable Development</b> in September 2015 "
            "along with 193 UN member countries. The <b>17 SDGs</b> and <b>169 targets</b> guide "
            "global development. India's progress is tracked by the <b>SDG India Index</b> published "
            "by NITI Aayog. This handbook covers every SDG in depth — India's score, state rankings, "
            "challenges, government schemes, and Budget/Survey linkage."
        )
        b.data_box(
            "India's Overall SDG Score (NITI Aayog SDG India Index 2023-24): 71/100 | "
            "Top State: Kerala (79) | Bottom State: Bihar (57) | "
            "Achieved SDGs: None yet | Frontrunner: SDG 3, 6, 7 | "
            "Laggard: SDG 1, 2, 10, 13"
        )
        b.tip(
            "SDG questions in RBI Grade B typically link SDGs to: "
            "government schemes, RBI's financial inclusion mandate, Budget allocations, "
            "and India's position in global reports (HDI, GHI, GGI, etc.)"
        )
    hb.chapter("Preface — SDGs: India's Commitment and Framework", preface)

    # ── SDG Framework Overview
    def framework(b):
        render_text(b, generate(
            """Write an exhaustive overview of the SDG framework for RBI Grade B 2026:
            1. History: MDGs → SDGs (2015)
            2. Structure: 17 Goals, 169 Targets, 232 Indicators
            3. India's institutional framework for SDG implementation
            4. NITI Aayog's role as nodal agency
            5. SDG India Index methodology
            6. VNR (Voluntary National Reviews) India's submissions
            7. Key international SDG reports India features in:
               - UN SDG Progress Report
               - UNDP Human Development Report
               - Global Hunger Index (GHI)
               - Gender Gap Index (WEF)
               - Global Multidimensional Poverty Index (UNDP/OPHI)
            8. RBI's contribution to SDGs (financial inclusion, green finance)
            9. Budget-SDG mapping framework
            10. TABLE: SDG | India Score 2023-24 | 2020-21 Score | Trend | Global Avg
            Include 30 framework MCQs.""",
            context
        ))
    hb.chapter("SDG Framework: History, Structure & India's Approach", framework)

    # ── Individual SDG chapters
    for sdg_num, sdg_name in tqdm(SDGS, desc="SDG chapters"):
        def sdg_content(b, num=sdg_num, name=sdg_name):
            render_text(b, gen_sdg_chapter(num, name, context))
        hb.chapter(f"SDG {sdg_num}: {sdg_name}", sdg_content)

    # ── SDG India Index Deep Analysis
    def index_analysis(b):
        render_text(b, generate(
            """Write EXHAUSTIVE analysis of SDG India Index 2023-24 for RBI Grade B 2026:

            1. Methodology: composite index construction
            2. TABLE: State | Overall Score | Rank | Top SDG | Weakest SDG | Category
               (All 36 states and UTs)
            3. TABLE: SDG Goal | National Average | Best State | Score | Worst State | Score
            4. Category-wise state distribution:
               - Achiever (score ≥ 75): list all states
               - Front Runner (65-74): list all states
               - Performer (50-64): list all states
               - Aspirant (< 50): list all states
            5. Key insights from 2023-24 vs 2020-21
            6. States with biggest improvement
            7. States that declined
            8. Urban vs Rural SDG gap
            9. North-South divide analysis
            10. District-level SDG Index: key findings

            Include 50 MCQs and 10 descriptive questions on SDG Index.""",
            context
        ))
    hb.chapter("SDG India Index 2023-24 — Complete State Analysis", index_analysis)

    # ── Goal-Scheme Mapping
    def scheme_mapping(b):
        render_text(b, generate(
            """Create a comprehensive SDG-SCHEME MAPPING for RBI Grade B 2026.

            For each of 17 SDGs, list ALL relevant government schemes:
            TABLE: SDG | Scheme Name | Ministry | Alignment | Budget 2026-27 Allocation

            Then create a REVERSE mapping:
            TABLE: Major Scheme | SDG 1 | SDG 2 | SDG 3 | ... SDG 17 | (mark X if relevant)

            Include: PM-KISAN, MGNREGA, Ayushman Bharat, Jal Jeevan Mission,
            PM Awas Yojana, NIPUN Bharat, Mission Shakti, PM Surya Ghar,
            Green Hydrogen Mission, MSME schemes, etc.

            This cross-reference is VERY useful for RBI Grade B integrated questions.""",
            context
        ))
    hb.chapter("SDG-to-Scheme Mapping — Complete Cross-Reference", scheme_mapping)

    # ── International Reports India Rankings
    def intl_reports(b):
        render_text(b, generate(
            """Write exhaustive coverage of INTERNATIONAL REPORTS tracking India's SDG progress:

            For each report:
            1. Human Development Index (UNDP): India rank, score, trend, components
            2. Global Hunger Index: India rank, score, category, components
            3. Gender Gap Index (WEF): India rank, score, components
            4. World Happiness Report: India rank
            5. Ease of Doing Business (World Bank): India rank history, reforms
            6. Global Competitiveness Index: India rank
            7. Environmental Performance Index: India rank
            8. Climate Change Performance Index: India rank
            9. Financial Development Index (IMF): India position
            10. Financial Inclusion Index (IMF, World Bank): India data
            11. Global Innovation Index: India rank (top 40?)
            12. Press Freedom Index: India rank

            TABLE: Report | India Rank | India Score | Global Avg | Year | Trend
            Include 30 MCQs on India's global rankings.""",
            context
        ))
    hb.chapter("India in International Reports — Rankings & Scores", intl_reports)

    # ── MCQ Bank 300+
    def mcq_bank(b):
        b.p("Comprehensive SDG MCQ bank at all difficulty levels.")
        render_text(b, gen_mcqs(
            "Sustainable Development Goals — all 17 SDGs, India Index, "
            "international reports, SDG-scheme linkage, SDG targets and indicators",
            count=150, context=context
        ))
        render_text(b, gen_mcqs(
            "SDG India Index state rankings, frontrunners, aspirants, "
            "India's performance on specific goals, international comparisons",
            count=150, context=context
        ))
    hb.chapter("MCQ Bank — 300+ Questions on SDGs", mcq_bank)

    # ── Descriptive 100
    def desc_bank(b):
        render_text(b, gen_descriptive_qs(
            "Sustainable Development Goals — India's progress, challenges, "
            "government initiatives, RBI's role in SDG financing, "
            "SDG India Index analysis, international context",
            context
        ))
    hb.chapter("Descriptive Question Bank — 100 Questions", desc_bank)

    # ── Interview 100
    def interview_bank(b):
        render_text(b, gen_interview_qs(
            "SDGs and India's development agenda — linking economic policy, "
            "RBI mandate, financial inclusion to SDG achievement",
            context
        ))
    hb.chapter("Interview Question Bank — 100 Questions", interview_bank)

    log.info("🖨️  Rendering PDF …")
    hb.build()
    log.info(f"✅  Volume 4 saved → {filepath}")
    return filepath


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    from scraper import scrape_niti_sdg
    ctx = scrape_niti_sdg()
    build_vol4(ctx)
