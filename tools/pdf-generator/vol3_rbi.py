"""
vol3_rbi.py — Volume 3: RBI Master Handbook
Covers: All rates, Monetary Policy, Banking System, Financial Markets, Reports, Dictionary.
"""

import logging
from tqdm import tqdm

from config import VOLUMES, OUTPUT_DIR
from pdf_builder import HandbookBuilder
from ai_generator import generate, gen_mcqs, gen_descriptive_qs, gen_interview_qs, gen_rbi_rate
from vol1_economic_survey import render_text

log = logging.getLogger("vol3")

# ─────────────────────────────────────────────────────────────────────────────
#  Part A: All RBI Rates
# ─────────────────────────────────────────────────────────────────────────────

RBI_RATES = [
    ("Repo Rate",          "The key policy rate at which RBI lends overnight to banks. Currently 6.25% (May 2025)."),
    ("Reverse Repo Rate",  "Rate at which RBI borrows from banks. Effectively replaced by SDF."),
    ("Standing Deposit Facility (SDF)", "Floor of LAF corridor. Rate at which banks park excess funds with RBI. SDF = Repo - 25 bps = 6.00%."),
    ("Marginal Standing Facility (MSF)", "Emergency borrowing rate for banks. MSF = Repo + 25 bps = 6.50%."),
    ("Bank Rate",          "Penal rate. Equal to MSF rate. Used for calculation of penalties on banks."),
    ("Cash Reserve Ratio (CRR)", "% of NDTL maintained as cash with RBI. Currently 4.00%. Earns NO interest."),
    ("Statutory Liquidity Ratio (SLR)", "% of NDTL maintained in approved securities. Currently 18.00%."),
    ("Liquidity Adjustment Facility (LAF)", "RBI's framework for managing daily liquidity: Repo + Reverse Repo + SDF + MSF."),
    ("Variable Rate Repo (VRR)",   "Auction-based repo at variable rate. Main liquidity injection tool."),
    ("Variable Rate Reverse Repo (VRRR)", "Auction-based reverse repo. Main liquidity absorption tool."),
    ("Base Rate",           "Old benchmark (pre-MCLR). Banks still have some Base Rate linked loans."),
    ("MCLR",               "Marginal Cost of Funds-based Lending Rate. Current benchmark for new floating rate loans."),
    ("External Benchmark Rate (EBR)", "New system: Repo-linked for retail and MSME loans. Mandatory since Oct 2019."),
    ("Call Money Rate",    "Overnight interbank lending rate. Operational target of monetary policy."),
    ("MIBOR",              "Mumbai Interbank Offer Rate. Benchmark for money market instruments."),
    ("91-Day T-Bill Rate", "Short-end government securities yield. Signals near-term rate expectations."),
    ("10-Year G-Sec Yield","Benchmark long-term rate. Affects government borrowing cost and capital markets."),
]

# ─────────────────────────────────────────────────────────────────────────────
#  Part B-G Chapter structures
# ─────────────────────────────────────────────────────────────────────────────

MONETARY_POLICY_TOPICS = [
    "Monetary Policy Committee (MPC): composition, voting, mandate",
    "Inflation targeting framework: 4% ± 2% CPI target, legal basis",
    "Policy corridor: SDF floor, Repo rate, MSF ceiling",
    "Monetary policy transmission: from Repo to lending rates",
    "Liquidity management framework: LAF, corridor theory",
    "Forward guidance and communication strategy",
    "MPC decisions timeline FY24-FY26 with rationale",
    "Inflation vs Growth trade-off in RBI decisions",
    "Neutral real rate concept and India's estimation",
    "Unconventional monetary policy tools",
]

BANKING_SYSTEM_TOPICS = [
    "Scheduled Commercial Banks (SCBs): classification and regulation",
    "Public Sector Banks: current count (12), performance metrics",
    "Private Sector Banks: market share, RBI licensing norms",
    "Regional Rural Banks (RRBs): sponsor banks, restructuring",
    "Small Finance Banks (SFBs): conversion from NBFC-MFI",
    "Payments Banks: business model, FDI norms",
    "Cooperative Banks: Urban/State/Central structure, RBI oversight since 2020",
    "Non-Banking Financial Companies (NBFCs): scale-based regulation",
    "Microfinance Institutions (MFIs): RBI framework 2022",
    "Asset Quality: GNPA, NNPA, PCR trends FY24-FY26",
    "Capital Adequacy: Basel III, CRAR norms, Tier 1/Tier 2",
    "Priority Sector Lending (PSL): targets, sub-targets, PSL certificates",
    "Financial Inclusion: Jan Dhan, banking correspondents",
    "Prompt Corrective Action (PCA) framework",
    "Digital Banking: mobile banking, internet banking stats",
]

FINANCIAL_MARKETS_TOPICS = [
    "Money Market: Call money, T-Bills, CPs, CDs, CMBs",
    "Government Securities Market: G-Sec, T-Bills, SDL, SGB",
    "Bond market: corporate bonds, credit rating, yield curve",
    "Equity Market: SEBI regulation, FPI limits",
    "Forex Market: RBI intervention, exchange rate management",
    "Derivatives: IRF, IRS, CDS, currency futures",
    "Primary market: ECB norms, Masala bonds",
    "GIFT City IFSC: current status, business volumes",
    "Repo market: TREPS, market repo",
    "RBI Retail Direct scheme",
]

RBI_REPORTS = [
    ("Annual Report",                    "Comprehensive review of RBI's activities, accounts, and economy"),
    ("Monetary Policy Report (MPR)",     "Quarterly report on inflation, growth, and policy rationale"),
    ("Financial Stability Report (FSR)", "Half-yearly assessment of financial system risks"),
    ("Report on Trend and Progress of Banking in India (RTP)", "Annual banking sector assessment"),
    ("State of the Economy (MPCR article)", "Monthly macroeconomic assessment"),
    ("Currency and Finance Report",       "Annual thematic deep-dive on specific topic"),
    ("Handbook of Statistics on Indian Economy", "Annual statistical compilation"),
    ("Report on Municipal Finance",       "Urban local body finance"),
    ("Report on Foreign Exchange Reserves", "Quarterly forex management review"),
    ("Financial Inclusion Index",         "Annual composite index of financial inclusion"),
    ("OBICUS Survey",                     "Order Book, Inventories and Capacity Utilisation Survey"),
    ("Consumer Confidence Survey",        "Bi-monthly consumer sentiment"),
    ("Inflation Expectations Survey",     "Bi-monthly household inflation expectations"),
]


def build_vol3(context: str = ""):
    vol_info = VOLUMES[3].copy()
    vol_info["vol_num"] = 3
    filepath = str(OUTPUT_DIR / vol_info["filename"])

    log.info(f"📗  Building {vol_info['title']} → {filepath}")
    hb = HandbookBuilder(vol_info, filepath)
    hb.cover()

    # ── Preface
    def preface(b):
        b.p(
            "Volume 3 is the <b>most critical volume</b> for RBI Grade B 2026. "
            "Since you are applying to JOIN the RBI, examiners expect deep knowledge "
            "of how RBI works: its tools, mandates, reports, and role in the economy. "
            "This handbook covers every rate, every framework, and every report — "
            "with definitions, current values, historical trends, and MCQs."
        )
        b.data_box(
            "Current RBI Rates (May 2025): Repo 6.25% | SDF 6.00% | MSF 6.50% | "
            "CRR 4.00% | SLR 18.00% | Bank Rate 6.50%"
        )
        b.tip(
            "Know the CORRIDOR: SDF (floor) → Repo (policy rate) → MSF (ceiling). "
            "The corridor width is 50 bps. This appears in EVERY RBI Grade B exam."
        )
    hb.chapter("Preface & RBI At a Glance", preface)

    # ── PART A: All RBI Rates
    hb.page_break()
    hb.h1("PART A — ALL RBI RATES: Complete Reference")

    # Summary table
    def rate_summary(b):
        b.h2("Master Rate Table — All RBI Policy Rates at a Glance")
        b.table(
            ["Rate/Tool", "Current Value", "Floor/Ceiling", "Purpose", "Changed Last"],
            [
                ["Repo Rate",       "6.25%", "Policy anchor", "Overnight lending to banks", "Feb 2025"],
                ["SDF Rate",        "6.00%", "LAF Floor",     "Parking excess liquidity",    "Feb 2025"],
                ["MSF Rate",        "6.50%", "LAF Ceiling",   "Emergency borrowing",         "Feb 2025"],
                ["Bank Rate",       "6.50%", "Penal rate",    "Penalties & NPA loans",       "Feb 2025"],
                ["CRR",             "4.00%", "Regulatory",    "Cash reserve requirement",    "Dec 2024"],
                ["SLR",             "18.00%","Regulatory",    "Approved security holding",   "Unchanged"],
                ["Reverse Repo",    "3.35%", "Legacy",        "Replaced by SDF (Dec 2021)",  "May 2022"],
            ]
        )
        b.note(
            "The LAF corridor post-SDF introduction: SDF (6.00%) — Repo (6.25%) — MSF (6.50%). "
            "Width = 50 bps symmetric. This replaced the old Reverse Repo corridor."
        )
    hb.chapter("PART A: RBI Rates — Summary & Context", rate_summary)

    for rate_name, description in tqdm(RBI_RATES, desc="RBI Rates"):
        def rate_content(b, rn=rate_name, desc=description):
            b.p(f"<i>{desc}</i>")
            b.spacer(0.2)
            render_text(b, gen_rbi_rate(rn, context))
        hb.chapter(f"Rate: {rate_name}", rate_content)

    # ── PART B: Monetary Policy
    hb.page_break()
    hb.h1("PART B — MONETARY POLICY FRAMEWORK")
    for topic in tqdm(MONETARY_POLICY_TOPICS, desc="MPC topics"):
        def mp_content(b, t=topic):
            render_text(b, generate(
                f"""Write an exhaustive section on "{t}" for RBI Grade B 2026.
                Include: definition, legal/regulatory basis, current status,
                historical evolution, importance for exam, 10 MCQs, 3 descriptive questions.
                Include all relevant RBI circular/notification references.""",
                context
            ))
        hb.chapter(f"Monetary Policy: {topic}", mp_content)

    # MPC Decisions Tracker
    def mpc_tracker(b):
        render_text(b, generate(
            """Create a COMPLETE MPC DECISIONS TRACKER for RBI Grade B 2026.

            TABLE: Meeting Date | Repo Decision | SDF Rate | Stance | CPI Projection | GDP Projection | Key Rationale

            Cover all MPC meetings from 2016 (MPC formation) to latest 2025.
            Then analyse:
            - Longest pause period
            - Rate hike cycle 2022-23
            - Rate cut cycle 2019-20
            - COVID emergency measures
            - Current stance and forward guidance

            Include 30 MCQs on MPC history and decisions.""",
            context
        ))
    hb.chapter("PART B: MPC Decisions Tracker — Complete History", mpc_tracker)

    # ── PART C: Banking System
    hb.page_break()
    hb.h1("PART C — BANKING SYSTEM")
    for topic in tqdm(BANKING_SYSTEM_TOPICS, desc="Banking topics"):
        def bank_content(b, t=topic):
            render_text(b, generate(
                f"""Write an exhaustive section on "{t}" for RBI Grade B 2026.
                Include: structure, current data, regulatory requirements, recent developments,
                challenges, RBI's supervisory role, 15 MCQs, 3 descriptive questions.""",
                context
            ))
        hb.chapter(f"Banking: {topic}", bank_content)

    # ── PART D: Financial Markets
    hb.page_break()
    hb.h1("PART D — FINANCIAL MARKETS")
    for topic in tqdm(FINANCIAL_MARKETS_TOPICS, desc="Market topics"):
        def mkt_content(b, t=topic):
            render_text(b, generate(
                f"""Write exhaustive content on "{t}" for RBI Grade B 2026.
                Include: market structure, key players, instruments, volumes,
                RBI's role, recent data, 15 MCQs, 3 descriptive questions.""",
                context
            ))
        hb.chapter(f"Markets: {topic}", mkt_content)

    # ── PART E: RBI Reports
    hb.page_break()
    hb.h1("PART E — ALL IMPORTANT RBI REPORTS")

    def reports_overview(b):
        b.h2("Complete Guide to RBI Publications")
        b.table(
            ["Report", "Frequency", "Purpose", "Key Finding Area", "Exam Importance"],
            [[r, "Annual/Quarterly/Half-yearly", desc, "Macro + Banking", "HIGH"]
             for r, desc in RBI_REPORTS]
        )
        b.tip("FSR and MPC reports are MOST frequently cited in RBI Grade B exams.")

    hb.chapter("PART E: RBI Reports — Overview", reports_overview)

    for report_name, desc in RBI_REPORTS:
        def report_content(b, rn=report_name, rd=desc):
            b.p(f"<i>{rd}</i>")
            render_text(b, generate(
                f"""Write exhaustive coverage of the RBI "{rn}" for RBI Grade B 2026.
                Include:
                1. Purpose and legal basis
                2. Frequency and release schedule
                3. Key sections/chapters
                4. Most important findings from latest edition (2024-25)
                5. Historical highlights worth knowing
                6. How examiners use this report in questions
                7. 10 MCQs based on this report
                8. 2 descriptive questions

                Include specific data/numbers from latest available report.""",
                context
            ))
        hb.chapter(f"RBI Report: {report_name}", report_content)

    # ── PART F: Dictionary (A-Z)
    hb.page_break()
    hb.h1("PART F — RBI TERMINOLOGY DICTIONARY (A–Z)")

    def dictionary_content(b):
        b.p(
            "This dictionary contains 1000+ terms used in RBI documents, policy statements, "
            "and exams. Every term is defined in exam-ready language with the context in which "
            "it appears in RBI Grade B questions."
        )
        for letter_group in ["A-C", "D-F", "G-I", "J-L", "M-O", "P-R", "S-U", "V-Z"]:
            b.h2(f"Terms: {letter_group}")
            render_text(b, generate(
                f"""Create dictionary entries for all important RBI/banking/economics terms
                starting with letters {letter_group}. Format each as:
                TERM | DEFINITION (1-2 sentences, exam-focused) | CONTEXT (where it appears)

                Include at minimum 15 terms per letter. Use TABLE: format.
                Focus on terms that appear in RBI Grade B exams, circulars, and policy documents.
                Include terms like: (examples for A-C)
                ALM, ARC, ASBA, AUM, Basel, BCBS, BIS, CAIIB, CAR, CBDC, CCB, CCP, CIBIL,
                CRR, CRILIC, CTS... etc.""",
                context
            ))

    hb.chapter("PART F: RBI Terminology Dictionary (1000+ Terms)", dictionary_content)

    # ── PART G: PYQ Mapping
    def pyq_map(b):
        render_text(b, generate(
            """Create a comprehensive PREVIOUS YEAR QUESTION MAPPING for RBI topics.

            TABLE: Year | Phase | Question Text (summarised) | Topic | Key Concept | Difficulty

            Cover 2015-2024 RBI Grade B exams.
            Then analysis:
            1. Most repeated topics (top 10)
            2. Topics that have NEVER been asked but are likely
            3. Topics with increasing trend
            4. 50 "Most Probable 2026" questions with answers

            Also map topics to: RBI Annual Report chapters, MPC Reports, FSR chapters.""",
            context
        ))
    hb.chapter("PART G: PYQ Mapping & 2026 Predictions", pyq_map)

    # ── Mega MCQ Bank (1000+)
    def mega_mcq(b):
        b.p("Comprehensive MCQ bank covering all RBI topics at all difficulty levels.")
        for part in tqdm(
            ["RBI Rates and LAF corridor",
             "MPC and monetary policy framework",
             "Banking system: PSBs, PVBs, RRBs, SFBs, Payments Banks",
             "Credit, NPA, Capital Adequacy, Basel norms",
             "Financial markets: money market, G-Sec, forex",
             "RBI reports: FSR, MPR, Annual Report, RTP",
             "Financial inclusion and priority sector lending",
             "Regulatory frameworks: PCA, IBC, SARFAESI"],
            desc="MCQ parts"
        ):
            b.h3(f"► {part}")
            render_text(b, gen_mcqs(part, count=100, context=context))
    hb.chapter("MEGA MCQ BANK — 1000+ Questions (All Parts)", mega_mcq)

    # ── 300 Descriptive
    def desc_bank(b):
        for part in ["RBI monetary policy and rates",
                     "Banking regulation and supervision",
                     "Financial markets and RBI operations"]:
            b.h2(f"► {part}")
            render_text(b, gen_descriptive_qs(part, context))
    hb.chapter("Descriptive Question Bank — 300 Questions", desc_bank)

    # ── 200 Interview
    def interview_bank(b):
        for part in ["RBI policy and mandate",
                     "Banking system knowledge",
                     "Financial stability and systemic risk"]:
            b.h2(f"► {part}")
            render_text(b, gen_interview_qs(part, context))
    hb.chapter("Interview Question Bank — 200 Questions", interview_bank)

    log.info("🖨️  Rendering PDF …")
    hb.build()
    log.info(f"✅  Volume 3 saved → {filepath}")
    return filepath


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    from scraper import scrape_rbi_monetary_policy, scrape_rbi_reports
    ctx = scrape_rbi_monetary_policy() + "\n\n" + scrape_rbi_reports()
    build_vol3(ctx)
