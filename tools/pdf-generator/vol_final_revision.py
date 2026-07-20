"""
vol_final_revision.py — Ultimate Revision Section
Appended as last section to all 5 volumes OR generated as standalone PDF.
Contains: Top 1000 Facts, 500 Numbers, 300 One-Liners, etc.
"""

import logging

from config import OUTPUT_DIR
from pdf_builder import HandbookBuilder
from ai_generator import generate
from vol1_economic_survey import render_text

log = logging.getLogger("revision")

REVISION_VOL_INFO = {
    "title":    "RBI Grade B 2026 — Ultimate Revision Master",
    "filename": "Vol_FINAL_Revision_Master.pdf",
    "subtitle": "Top 1000 Facts · 500 Numbers · Last Week + Last Day Notes · Most Probable Questions",
    "color":    (0.05, 0.05, 0.35),
    "vol_num":  "R",
}


def build_revision(context: str = ""):
    filepath = str(OUTPUT_DIR / REVISION_VOL_INFO["filename"])
    log.info(f"📔  Building Ultimate Revision Section → {filepath}")

    hb = HandbookBuilder(REVISION_VOL_INFO, filepath)
    hb.cover()

    # ── Top 1000 Facts
    def facts_1000(b):
        b.p(
            "This section lists the <b>1000 most important facts</b> for RBI Grade B 2026. "
            "Every fact here has been selected based on: historical exam frequency, "
            "relevance to 2025-26 developments, and likelihood of appearing in 2026."
        )
        b.tip("Read this section at least 5 times in the last week before exam.")

        for batch_topic in [
            "GDP, GVA, growth rates — all sectors FY24/FY25/FY26/FY27",
            "Inflation — CPI, WPI, Core, Food, Fuel; MPC decisions",
            "Fiscal deficit, revenue deficit, primary deficit, debt-GDP ratio",
            "External sector — forex reserves, CAD, FDI, FPI, remittances",
            "RBI rates — Repo, SDF, MSF, CRR, SLR, Bank Rate history",
            "Banking sector — NPA ratios, credit growth, CRAR, PSB count",
            "Agriculture — production records, MSP, PM-KISAN, credit",
            "Budget 2026-27 — allocations, tax changes, new schemes",
            "Government schemes — launch years, ministries, key numbers",
            "SDGs — India scores, state rankings, key indicators",
            "International organisations — India's role, subscriptions",
            "Committees and reports — name→topic→year mapping",
        ]:
            b.h3(f"Facts: {batch_topic}")
            render_text(b, generate(
                f"""List the TOP 85 most important FACTS about "{batch_topic}" for RBI Grade B 2026.
                Format each fact as:
                FACT NUMBER. [Category] <Bold Key Term>: <fact with specific number/data>
                (Source: <Economic Survey/Budget/RBI/NITI>)

                Facts must be:
                - Specific (include exact numbers)
                - Exam-relevant (type of fact that appears in MCQs)
                - Current (FY25/FY26 data wherever available)
                No vague statements. Every fact must have a number or specific claim.""",
                context
            ))

    hb.chapter("TOP 1000 FACTS — Complete Exam Reference", facts_1000)

    # ── Top 500 Numbers
    def numbers_500(b):
        b.tip(
            "These 500 numbers are the MOST TESTED in RBI Grade B exams. "
            "If you know all these, you can answer 70% of numerical MCQs."
        )
        render_text(b, generate(
            """Create the TOP 500 NUMBERS for RBI Grade B 2026 exam.
            Format as TABLE: Number | What It Represents | Period | Source | Memory Trick

            Organise into sections:
            1. GDP and Growth (50 numbers)
            2. Inflation and Prices (30 numbers)
            3. Fiscal Indicators (40 numbers)
            4. External Sector (30 numbers)
            5. RBI Policy Rates (25 numbers)
            6. Banking Sector Metrics (40 numbers)
            7. Agriculture (30 numbers)
            8. Budget Allocations — Top 50 (50 numbers)
            9. Government Scheme Numbers (80 numbers)
            10. Social Indicators (40 numbers)
            11. SDG Scores (30 numbers)
            12. Infrastructure Targets (30 numbers)
            13. International Rankings (25 numbers)

            Total = 500 numbers. For each, provide a 3-word memory trick.""",
            context
        ))

    hb.chapter("TOP 500 NUMBERS — Numerical Data Master Reference", numbers_500)

    # ── Top 300 One-Liners
    def oneliners_300(b):
        b.tip(
            "One-liners are the fastest revision tool. "
            "Read all 300 the night before the exam."
        )
        render_text(b, generate(
            """Create 300 ONE-LINERS for RBI Grade B 2026 exam.
            Format: NUMBER. TOPIC: One-liner fact (in bold key term).

            Categories (25 each):
            1. Economic Survey 2025-26 highlights
            2. Budget 2026-27 key decisions
            3. RBI policy rates and tools
            4. MPC decisions and monetary policy
            5. Banking sector milestones
            6. Agriculture and food security
            7. Industry and manufacturing
            8. Services and digital economy
            9. Employment and social sector
            10. Government schemes (agriculture)
            11. Government schemes (health and education)
            12. Government schemes (financial inclusion)

            One-liners should be: short, specific, memorable, and exam-ready.
            Example: "GDP Growth FY26: India estimated at 6.5% real — highest among G20 economies."
            """,
            context
        ))
    hb.chapter("TOP 300 ONE-LINERS — Rapid Revision Cards", oneliners_300)

    # ── Top 200 Expected MCQs
    def expected_mcqs(b):
        b.p(
            "These 200 MCQs are the <b>most probable questions for RBI Grade B 2026</b> "
            "based on: exam pattern analysis, current affairs weight, and topic recurrence."
        )
        render_text(b, generate(
            """Generate the TOP 200 MOST PROBABLE MCQs for RBI Grade B 2026.

            Selection criteria:
            - Based on exam pattern of 2018-2024
            - Topics gaining prominence in 2025-26
            - Numbers from Economic Survey and Budget 2026-27
            - RBI policy developments 2024-25

            Format each MCQ:
            MCQ: Q<n>. [Topic Tag] [Difficulty] Question text
            (a) option1  (b) option2  (c) option3  (d) option4
            ANSWER: (x) Brief explanation.

            Distribute across:
            - Economic Survey: 50 MCQs
            - Budget 2026-27: 50 MCQs
            - RBI and Banking: 60 MCQs
            - SDGs and Schemes: 40 MCQs""",
            context
        ))
    hb.chapter("TOP 200 MOST PROBABLE MCQs for RBI Grade B 2026", expected_mcqs)

    # ── Top 100 Descriptive
    def expected_desc(b):
        b.p(
            "Top 100 most probable descriptive questions. "
            "Prepare model answers for at least 50 of these."
        )
        render_text(b, generate(
            """List the TOP 100 MOST PROBABLE DESCRIPTIVE QUESTIONS for RBI Grade B 2026 Phase 2.

            For each question, provide:
            1. The question
            2. Marks likely assigned [15/20/30]
            3. Key points to cover (5 bullet points)
            4. One key data point to mention
            5. Conclusion angle

            Distribute across all topics:
            - Monetary Policy: 20 questions
            - Fiscal Policy and Budget: 20 questions
            - Banking and Financial Stability: 20 questions
            - External Sector: 10 questions
            - Agriculture and Rural Economy: 10 questions
            - Sustainable Development / SDGs: 10 questions
            - Government Schemes and Policy: 10 questions""",
            context
        ))
    hb.chapter("TOP 100 PROBABLE DESCRIPTIVE QUESTIONS — With Answer Framework", expected_desc)

    # ── Top 100 Interview Questions
    def expected_interview(b):
        render_text(b, generate(
            """List TOP 100 MOST PROBABLE INTERVIEW QUESTIONS for RBI Grade B 2026.
            For each: ideal answer framework (3 sentences), key points, and what RBI panel looks for.

            Mix of:
            - "What is your understanding of RBI's mandate?" (basic)
            - "How would you explain the current inflation-growth dilemma?" (analytical)
            - "What policy would you suggest to reduce CAD?" (opinion)
            - "What do you see as RBI's biggest challenge in FY27?" (current affairs)
            - "Why do you want to join RBI?" (HR)
            - "What newspapers and RBI publications do you follow?" (orientation)
            - "Explain the LAF corridor to a layman" (communication)
            - "What is your take on CBDC vs UPI?" (technology)
            - "How does India's fiscal deficit affect monetary policy?" (integrated)
            - "Describe the transmission of Repo rate cut to home loan rates" (technical)""",
            context
        ))
    hb.chapter("TOP 100 INTERVIEW QUESTIONS — With Model Answers", expected_interview)

    # ── Last Week Plan
    def last_week(b):
        render_text(b, generate(
            """Create a LAST WEEK BEFORE EXAM study plan for RBI Grade B 2026.

            Day-wise plan (7 days):
            DAY 1: [topic allocation + time slots + what to revise + don'ts]
            DAY 2: ...continuing...

            Include:
            - Morning/Evening session split
            - Which sections of each volume to cover each day
            - Test yourself questions for each day
            - What NOT to start new in last week
            - Health and sleep schedule
            - Checklist of must-cover topics

            Then: LAST 3 DAYS intensive plan
            Then: EXAM DAY MORNING checklist (60-minute rapid revision)""",
            context
        ))
    hb.chapter("Last Week Before Exam — Day-by-Day Study Plan", last_week)

    # ── Last Day Revision
    def last_day(b):
        b.tip("Read this section on the evening before exam day. Max 2 hours.")
        render_text(b, generate(
            """Create LAST DAY REVISION NOTES for RBI Grade B 2026.

            Structure as:
            1. TOP 50 NUMBERS to glance through (table format)
            2. TOP 20 SCHEMES with key fact each
            3. ALL RBI RATES (current values)
            4. BUDGET 2026-27 top 10 announcements
            5. ECONOMIC SURVEY top 10 findings
            6. SDG India top scorers and bottom scorers
            7. TOP 10 MPC decisions (dates and decisions)
            8. Common traps/mistakes in RBI Grade B exams
            9. Exam strategy: time management per section
            10. What to do if you don't know an answer

            Keep it SHORT and HIGH-DENSITY. This is a rapid-fire reference, not a chapter.""",
            context
        ))
    hb.chapter("Last Day Revision Notes — Everything in 2 Hours", last_day)

    log.info("🖨️  Rendering PDF …")
    hb.build()
    log.info(f"✅  Revision Volume saved → {filepath}")
    return filepath


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    build_revision()
