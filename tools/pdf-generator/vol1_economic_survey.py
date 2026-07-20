"""
vol1_economic_survey.py — Volume 1: Economic Survey 2025-26 Master Handbook
Generates a 150+ page PDF with all chapters, data, MCQs, descriptive Qs, interviews.
"""

import logging
from pathlib import Path
from tqdm import tqdm

from config import VOLUMES, OUTPUT_DIR
from pdf_builder import HandbookBuilder
from ai_generator import (
    generate, gen_chapter_overview, gen_data_extraction,
    gen_deep_analysis, gen_mcqs, gen_descriptive_qs,
    gen_interview_qs, gen_data_bank
)

log = logging.getLogger("vol1")

# ─────────────────────────────────────────────────────────────────────────────
#  Content map for Economic Survey 2025-26
# ─────────────────────────────────────────────────────────────────────────────

CHAPTERS = [
    {
        "num": "1",
        "title": "State of the Economy",
        "topics": [
            "GDP growth FY26 estimate (6.5% real) and FY27 projection (6.8-7.2%)",
            "Gross Value Added (GVA) sector-wise",
            "Real vs Nominal GDP",
            "Per capita income trends",
            "India's position in global growth rankings",
        ]
    },
    {
        "num": "2",
        "title": "Fiscal Developments",
        "topics": [
            "Fiscal deficit FY26 (4.3% target), Revenue deficit, Primary deficit",
            "Tax revenue: Direct and Indirect collections",
            "GST revenues FY26 monthly trends",
            "Capital expenditure push: ₹11.11 lakh crore allocation",
            "State finances and debt-GDP trajectory",
        ]
    },
    {
        "num": "3",
        "title": "External Sector",
        "topics": [
            "Current Account Deficit (CAD) as % of GDP",
            "Merchandise exports/imports and trade balance",
            "Services trade surplus",
            "Forex reserves position",
            "FDI and FPI inflows",
            "Remittances: India as top recipient",
            "Exchange rate management",
        ]
    },
    {
        "num": "4",
        "title": "Monetary Management and Financial Intermediation",
        "topics": [
            "RBI policy rates: Repo 6.5% → trajectory",
            "Inflation targeting: CPI within 4±2% band",
            "Liquidity management: LAF, SDF, MSF corridor",
            "Credit growth trends (non-food credit)",
            "NPA ratios: GNPA below 3% milestone",
            "Bank credit to GDP ratio",
        ]
    },
    {
        "num": "5",
        "title": "Prices and Inflation",
        "topics": [
            "CPI headline inflation FY26",
            "Food inflation volatility",
            "Core inflation trends",
            "WPI inflation",
            "Inflation expectations survey",
            "State-wise inflation differentials",
        ]
    },
    {
        "num": "6",
        "title": "Agriculture and Food Management",
        "topics": [
            "Agriculture GDP growth FY26",
            "Kharif and Rabi production estimates",
            "MSP revision — all 23 crops",
            "Food grain production record",
            "PM-KISAN beneficiaries and outlay",
            "Agriculture credit flow target",
            "e-NAM and crop diversification",
        ]
    },
    {
        "num": "7",
        "title": "Industry",
        "topics": [
            "IIP growth trends",
            "Manufacturing sector performance",
            "PLI scheme status across 14 sectors",
            "MSME contribution to GDP and exports",
            "Capacity utilization RBI survey",
            "Infrastructure sector: Core 8 Industries",
        ]
    },
    {
        "num": "8",
        "title": "Services Sector",
        "topics": [
            "Services GDP growth (highest contributor ~54%)",
            "IT/BPM exports",
            "Tourism: foreign exchange earnings",
            "Financial services growth",
            "Real estate and construction",
            "Start-up ecosystem: unicorns count",
        ]
    },
    {
        "num": "9",
        "title": "Employment and Labour Markets",
        "topics": [
            "PLFS: Urban unemployment rate",
            "Labour force participation rate (LFPR)",
            "PMEGP employment generated",
            "MGNREGA person-days generated",
            "Gig economy workers estimate",
            "Formal vs informal employment",
            "EPFO/ESIC new registrations",
        ]
    },
    {
        "num": "10",
        "title": "Social Sector",
        "topics": [
            "Poverty headcount ratio (Multidimensional Poverty Index update)",
            "PM Poshan: beneficiaries",
            "Ayushman Bharat: cards issued and hospital admissions",
            "Jal Jeevan Mission: coverage %",
            "Housing for All: PM Awaas Yojana progress",
            "Swachh Bharat: ODF+ status",
        ]
    },
    {
        "num": "11",
        "title": "Education",
        "topics": [
            "Gross Enrolment Ratio (GER) at all levels",
            "National Education Policy 2020 implementation",
            "PM SHRI schools rollout",
            "NIPUN Bharat: foundational literacy targets",
            "Higher education ranking: India's QS rank improvement",
            "Samagra Shiksha allocation",
        ]
    },
    {
        "num": "12",
        "title": "Health",
        "topics": [
            "Health expenditure as % of GDP target (2.5% by 2025)",
            "Ayushman Bharat PM-JAY coverage",
            "Infant Mortality Rate (IMR) and Under-5 Mortality",
            "Maternal Mortality Rate (MMR) progress",
            "National Health Mission outcomes",
            "Insurance penetration in health",
        ]
    },
    {
        "num": "13",
        "title": "Climate Change and Environment",
        "topics": [
            "India's NDC commitments and 2030 targets",
            "Renewable energy capacity: 500 GW target by 2030",
            "Solar, Wind, Hydro installed capacity",
            "Carbon emission intensity reduction",
            "National Green Hydrogen Mission",
            "Green Credit Programme",
            "MISHTI mangrove initiative",
        ]
    },
    {
        "num": "14",
        "title": "Infrastructure",
        "topics": [
            "National Infrastructure Pipeline (NIP) — ₹111 lakh crore",
            "PM Gati Shakti platform status",
            "Roads: NH construction km record",
            "Railways: capital expenditure",
            "Airports: UDAN scheme",
            "PM Gatishakti NMP nodes",
            "Sagarmala port-led development",
        ]
    },
    {
        "num": "15",
        "title": "Digital Economy and Technology",
        "topics": [
            "UPI transaction volumes and value",
            "Digital India: internet subscribers",
            "India Stack: Aadhaar, UPI, DigiLocker",
            "AI and semiconductor policy",
            "IndiaAI Mission allocation",
            "Semiconductor fab incentives",
            "DPDP Act implementation",
        ]
    },
]


# ─────────────────────────────────────────────────────────────────────────────
#  Content renderer  (converts AI text → PDF builder calls)
# ─────────────────────────────────────────────────────────────────────────────

def render_text(hb: HandbookBuilder, text: str):
    """
    Parse AI-generated text and route to appropriate PDF builder methods.
    Handles: SECTION:, BULLET:, NOTE:, TABLE:, MCQ:, DESCQ:, INTERVIEW:
    """
    if not text:
        return

    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()

        if not line:
            i += 1
            continue

        if line.upper().startswith("SECTION:"):
            hb.h2(line[8:].strip())
        elif line.upper().startswith("SUBSECTION:"):
            hb.h3(line[11:].strip())
        elif line.upper().startswith("BULLET:"):
            hb.bullets([line[7:].strip()])
        elif line.upper().startswith("NOTE:"):
            hb.note(line[5:].strip())
        elif line.upper().startswith("TIP:"):
            hb.tip(line[4:].strip())
        elif line.upper().startswith("DATA:"):
            hb.data_box(line[5:].strip())
        elif line.upper().startswith("TABLE:"):
            # Collect pipe-separated rows until blank line
            rows = []
            i += 1
            while i < len(lines) and lines[i].strip():
                rows.append(lines[i].strip())
                i += 1
            if rows:
                headers = [c.strip() for c in rows[0].split("|") if c.strip()]
                data_rows = []
                for row in rows[1:]:
                    cells = [c.strip() for c in row.split("|") if c.strip()]
                    if cells:
                        # Pad short rows
                        while len(cells) < len(headers):
                            cells.append("")
                        data_rows.append(cells[:len(headers)])
                if headers and data_rows:
                    hb.table(headers, data_rows)
            continue
        elif line.upper().startswith("MCQ:"):
            # Parse MCQ block (next 6 lines expected)
            q_text = line[4:].strip()
            opts, ans, expl = [], "", ""
            j = i + 1
            while j < len(lines) and j < i + 8:
                l2 = lines[j].strip()
                if l2.startswith("(") and l2[1].lower() in "abcd":
                    opts.append(l2[3:].strip() if len(l2) > 3 else l2)
                elif l2.upper().startswith("ANSWER:"):
                    ans_part = l2[7:].strip()
                    if "—" in ans_part:
                        ans, expl = ans_part.split("—", 1)
                    else:
                        ans = ans_part
                j += 1
            i = j - 1
            # Extract Q number from q_text
            import re
            m = re.match(r"Q(\d+)\.\s*(?:\[.*?\])?\s*(.*)", q_text, re.DOTALL)
            if m:
                qnum, qbody = int(m.group(1)), m.group(2)
            else:
                qnum, qbody = 0, q_text
            hb.mcq(qnum, qbody, opts[:4], ans.strip(), expl.strip())
        elif line.upper().startswith("DESCQ:"):
            q_text = line[6:].strip()
            import re
            m = re.match(r"Q(\d+)\.\s*\[(\d+)\s*Marks?\]\s*(.*)", q_text, re.DOTALL)
            if m:
                qnum, marks, qbody = int(m.group(1)), int(m.group(2)), m.group(3)
            else:
                qnum, marks, qbody = 0, 15, q_text
            # Collect model answer
            ans_lines = []
            j = i + 1
            while j < len(lines) and lines[j].strip():
                l2 = lines[j].strip()
                if l2.upper().startswith("MODEL ANSWER:"):
                    l2 = l2[13:].strip()
                ans_lines.append(l2)
                j += 1
            i = j - 1
            hb.descriptive_q(qnum, marks, qbody, " ".join(ans_lines))
        else:
            # Regular paragraph
            hb.p(line)

        i += 1


# ─────────────────────────────────────────────────────────────────────────────
#  Chapter builder
# ─────────────────────────────────────────────────────────────────────────────

def build_chapter(hb: HandbookBuilder, ch: dict, context: str):
    title = f"Chapter {ch['num']}: {ch['title']}"
    log.info(f"  Building {title} …")

    def content(b: HandbookBuilder):
        # 1. Overview
        b.h2("1. Chapter Overview")
        render_text(b, gen_chapter_overview(ch['title'], "Economic Survey 2025-26 Master Handbook", context))

        # 2. Data Extraction
        b.page_break()
        b.h2("2. Complete Data Extraction & Analysis")
        for topic in tqdm(ch['topics'], desc=f"  Ch{ch['num']} topics", leave=False):
            b.h3(f"► {topic}")
            render_text(b, gen_data_extraction(topic, context))
            b.spacer(0.2)

        # 3. Deep Analysis
        b.page_break()
        b.h2("3. Deep Analysis")
        render_text(b, gen_deep_analysis(ch['title'], context))

        # 4. MCQ Bank
        b.page_break()
        b.h2(f"4. MCQ Bank — {ch['title']}")
        b.note("Practice these MCQs at all difficulty levels before the exam.")
        render_text(b, gen_mcqs(ch['title'], count=35, context=context))

        # 5. Descriptive Questions
        b.page_break()
        b.h2(f"5. Descriptive Questions — {ch['title']}")
        render_text(b, gen_descriptive_qs(ch['title'], context))

        # 6. Interview Questions
        b.h2(f"6. Interview Questions — {ch['title']}")
        render_text(b, gen_interview_qs(ch['title'], context))

    hb.chapter(title, content)


# ─────────────────────────────────────────────────────────────────────────────
#  Volume 1 main builder
# ─────────────────────────────────────────────────────────────────────────────

def build_vol1(context: str = ""):
    vol_info = VOLUMES[1].copy()
    vol_info["vol_num"] = 1
    filepath = str(OUTPUT_DIR / vol_info["filename"])

    log.info(f"📘  Building {vol_info['title']} → {filepath}")

    hb = HandbookBuilder(vol_info, filepath)

    # ── Cover page
    hb.cover()

    # ── Preface
    def preface(b: HandbookBuilder):
        b.p(
            "This handbook is your <b>complete reference</b> for Economic Survey 2025-26 "
            "questions in RBI Grade B 2026 exam — Phase 1 (ESI), Phase 2 (DSE), and the "
            "Interview round. Every chapter, every number, every table from the official "
            "survey has been extracted, explained, and converted into exam-ready content."
        )
        b.p(
            "The Economic Survey 2025-26 was presented by the Chief Economic Adviser "
            "to the Finance Ministry. It provides the government's assessment of the economy "
            "and sets the intellectual backdrop for the Union Budget. RBI Grade B examiners "
            "draw heavily from it — especially the first chapter (State of Economy) and "
            "chapters on fiscal, monetary, and external sectors."
        )
        b.tip(
            "Focus on NUMBERS. The exam tests specific figures — GDP growth, fiscal deficit %, "
            "inflation rates, credit growth. This handbook lists all of them with memory tricks."
        )
        b.data_box(
            "India's Real GDP Growth: FY24 = 8.2% | FY25 = 7.4% (estimated) | "
            "FY26 = 6.5% (projected) | FY27 = 6.8-7.2% (as per Economic Survey)"
        )
    hb.chapter("Preface & How to Use This Handbook", preface)

    # ── Chapters
    for ch in tqdm(CHAPTERS, desc="Chapters"):
        build_chapter(hb, ch, context)

    # ── RBI Grade B Data Bank
    def data_bank_chapter(b: HandbookBuilder):
        b.h2("The Ultimate Number Reference for RBI Grade B 2026")
        b.tip(
            "This section is the MOST IMPORTANT for last-week revision. "
            "Every number here has appeared or is likely to appear in the exam."
        )
        render_text(b, gen_data_bank("Economic Survey 2025-26", context))
    hb.chapter("RBI Grade B Data Bank — Economic Survey 2025-26", data_bank_chapter)

    # ── Mega MCQ Bank (500+ total via chapters; add 100 more cross-topic here)
    def mega_mcq(b: HandbookBuilder):
        b.p(
            "This section contains cross-topic MCQs covering the full Economic Survey. "
            "These questions integrate multiple chapters and test holistic understanding."
        )
        render_text(b, gen_mcqs(
            "Economic Survey 2025-26 — all chapters combined — GDP, Inflation, "
            "Fiscal, External, Banking, Agriculture, Industry, Services, "
            "Employment, Social Sector, Education, Health, Infrastructure, Climate",
            count=100, context=context
        ))
    hb.chapter("Mega MCQ Bank — Cross-Chapter Integration (100 Questions)", mega_mcq)

    # ── 100 Descriptive Questions Summary
    def mega_desc(b: HandbookBuilder):
        b.p("Comprehensive descriptive question bank covering all survey chapters.")
        render_text(b, gen_descriptive_qs(
            "Economic Survey 2025-26 — comprehensive coverage of all major chapters "
            "including state of economy, fiscal, monetary, agriculture, industry, "
            "services, employment, social sector, and sustainability",
            context=context
        ))
    hb.chapter("Comprehensive Descriptive Question Bank (100 Questions)", mega_desc)

    # ── Previous Year Question Mapping
    def pyq_chapter(b: HandbookBuilder):
        render_text(b, generate(
            """Create a PREVIOUS YEAR QUESTION MAPPING table for RBI Grade B ESI/DSE exams
            related to Economic Survey topics. Cover years 2018-2024.

            TABLE: Year | Paper | Question Type | Topic | Key Concept Tested | Answer Clue

            Then add analysis:
            - Most repeated topics
            - Topics gaining prominence
            - Likely topics for 2026 based on trends
            Include 20 "Most Probable for 2026" questions with answers.""",
            context
        ))
    hb.chapter("Previous Year Question Mapping & 2026 Predictions", pyq_chapter)

    # ── Revision Notes
    def revision(b: HandbookBuilder):
        b.h2("Last Week Revision — Economic Survey Checklist")
        render_text(b, generate(
            """Create last-week and last-day revision notes for Economic Survey 2025-26.
            Format:
            SECTION: Last Week (7 days) — Day-wise study plan
            SECTION: Last Day — What to revise in final 24 hours
            SECTION: Exam Morning Checklist — Key numbers to recall
            Include mnemonics for top 50 numbers.""",
            context
        ))
    hb.chapter("Revision Notes — Last Week & Last Day", revision)

    # ── Build PDF
    log.info("🖨️  Rendering PDF …")
    hb.build()
    log.info(f"✅  Volume 1 saved → {filepath}")
    return filepath


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    from scraper import scrape_economic_survey_overview
    ctx = scrape_economic_survey_overview()
    build_vol1(ctx)
