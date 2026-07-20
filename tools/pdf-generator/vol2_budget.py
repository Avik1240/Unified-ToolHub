"""
vol2_budget.py — Volume 2: Union Budget 2026-27 Master Handbook
"""

import logging
from tqdm import tqdm

from config import VOLUMES, OUTPUT_DIR
from pdf_builder import HandbookBuilder
from ai_generator import (
    generate, gen_chapter_overview, gen_mcqs,
    gen_descriptive_qs, gen_interview_qs, gen_data_bank, render_text
)
from vol1_economic_survey import render_text

log = logging.getLogger("vol2")

# ─────────────────────────────────────────────────────────────────────────────
#  Budget 2026-27 chapter map
# ─────────────────────────────────────────────────────────────────────────────

BUDGET_CHAPTERS = [
    {
        "num": "1",
        "title": "Budget at a Glance — Key Aggregates",
        "prompt": """Write exhaustive chapter on Union Budget 2026-27 aggregate numbers:
        - Total Receipts and Total Expenditure (₹53.5 lakh crore total expenditure)
        - Revenue Receipts vs Capital Receipts breakdown
        - Tax Revenue (Direct + Indirect), Non-Tax Revenue
        - Fiscal Deficit: 4.3% of GDP target
        - Revenue Deficit and Primary Deficit
        - Effective Revenue Deficit
        - Debt-GDP ratio: 55.6%
        - Borrowings: gross and net market borrowings
        - GDP nominal assumed for calculations (approx ₹346 lakh crore)
        TABLE: Indicator | FY25 Actual | FY26 BE | FY26 RE | FY27 BE | % Change
        Include all budget arithmetic and definitions of each term."""
    },
    {
        "num": "2",
        "title": "Tax Revenue — Direct & Indirect Taxes",
        "prompt": """Write exhaustive chapter on Budget 2026-27 tax proposals:
        - Income Tax: new slab structure, rebate changes (zero tax up to ₹12 lakh)
        - Corporate Tax: effective rate, surcharge changes
        - TDS/TCS rationalization measures
        - GST revenue projections
        - Customs duty changes (sector-wise)
        - Excise duty changes
        - Securities Transaction Tax
        - Tax buoyancy assumptions
        TABLE: Tax Head | FY25 Actual | FY26 RE | FY27 BE | Growth%
        Include all revenue forgone/gained from tax proposals."""
    },
    {
        "num": "3",
        "title": "Capital Expenditure & Infrastructure Push",
        "prompt": """Write exhaustive chapter on Budget 2026-27 capex:
        - Total Capex: ₹11.21 lakh crore (estimate for FY27)
        - Capex as % of GDP
        - Ministry-wise top capex allocations
        - Roads and Highways: NHAI allocation
        - Railways capex
        - Defence capex
        - Urban infrastructure
        - Grants in Aid for capital assets to states
        - PM Gati Shakti connectivity projects
        TABLE: Ministry | FY26 BE | FY27 BE | Change | Key Projects"""
    },
    {
        "num": "4",
        "title": "Ministry-wise Allocations — Complete Table",
        "prompt": """Write the complete ministry-wise budget allocation table for Budget 2026-27.
        Cover ALL major ministries. For each: allocation, previous year comparison, key schemes funded.

        TABLE: Ministry | FY25 Actual | FY26 BE | FY26 RE | FY27 BE | % Change | Key Scheme

        Then for TOP 20 ministries by allocation, write a paragraph on key announcements.
        Must include: Defence, Home, Finance, Road Transport, Railways, Agriculture,
        Education, Health, Rural Development, Jal Shakti, Housing, MSME, Commerce,
        Chemicals, Electronics, Power, New & Renewable Energy, Space, Atomic Energy."""
    },
    {
        "num": "5",
        "title": "Agriculture & Rural Economy Allocations",
        "prompt": """Write exhaustive budget chapter on Agriculture allocations 2026-27:
        - Agriculture Ministry: total allocation
        - PM-KISAN: beneficiary count, per-beneficiary amount, total outlay
        - PM Fasal Bima Yojana (PMFBY): allocation and coverage
        - Agriculture Infrastructure Fund: corpus and disbursements
        - Natural Farming Mission: new allocation
        - Digital Agriculture Mission
        - Farmer Producer Organisations (FPO) scheme
        - Crop Diversification Programme
        - Animal Husbandry allocation
        - Fisheries PM Matsya Sampada Yojana
        - Rural Development: MGNREGA allocation
        - PMGSY road connectivity
        - DAY-NRLM: self-help groups coverage
        TABLE: Scheme | Ministry | FY27 BE | Purpose | SDG Link"""
    },
    {
        "num": "6",
        "title": "Education, Health & Social Sector",
        "prompt": """Write exhaustive budget chapter:

        EDUCATION:
        - Samagra Shiksha allocation
        - PM SHRI schools funding
        - Higher Education Finance Agency (HEFA)
        - National Education Policy implementation funds
        - IITs/IIMs/NITs expansion
        - Skill development: PMKVY allocation
        - Research & Development: ANRF corpus

        HEALTH:
        - Ayushman Bharat PM-JAY: allocation and expansion (to all above 70 yrs)
        - National Health Mission
        - Pradhan Mantri Ayushman Bharat Health Infrastructure Mission
        - AIIMS expansion
        - Biopharma SHAKTI initiative (new Budget 2026-27 announcement)
        - Mental health initiative

        SOCIAL WELFARE:
        - PM Poshan: mid-day meal scheme
        - National Social Assistance Programme (NSAP)
        - PM Awas Yojana (Urban + Rural)
        - Jal Jeevan Mission
        - Swachh Bharat Mission
        TABLE: Scheme | Allocation | Beneficiaries | Key Target FY27"""
    },
    {
        "num": "7",
        "title": "Manufacturing, MSME & Industry",
        "prompt": """Write exhaustive budget chapter:
        - PLI schemes: 14 sectors, total outlay, progress and new push
        - Make in India 2.0 provisions
        - Semiconductor Mission: India Semiconductor Research Centre
        - National Manufacturing Mission (new Budget 2026-27 initiative)
        - MSME: Emergency Credit Line Guarantee Scheme (ECLGS) extension
        - Udyam registration targets
        - Textile sector schemes
        - Pharma cluster development
        - Steel, Cement, Chemicals sectoral support
        - Defence manufacturing indigenisation
        TABLE: Sector | PLI Outlay | Target | Achievement% | Key Companies"""
    },
    {
        "num": "8",
        "title": "Digital India, AI & New-Age Economy",
        "prompt": """Write exhaustive budget chapter on technology allocations:
        - IndiaAI Mission: ₹10,372 crore outlay
        - AI compute capacity: 10,000+ GPU cluster
        - Semiconductor fab incentives
        - BharatNet Phase III
        - Digital Public Infrastructure (DPI) expansion
        - DPDP Act data governance framework
        - Cyber security fund
        - Startup India provisions
        - Deep Tech Fund
        - Space economy: Indian Space Policy and private sector
        - Drone ecosystem
        - EV ecosystem support
        TABLE: Initiative | Allocation | Target | Timeline"""
    },
    {
        "num": "9",
        "title": "Green Economy, Climate & Energy",
        "prompt": """Write exhaustive budget chapter:
        - PM Surya Ghar Muft Bijli Yojana (rooftop solar)
        - National Green Hydrogen Mission: ₹19,744 crore
        - Green Credit Programme provisions
        - Carbon market (CETS) development
        - Climate Finance taxonomy
        - MISHTI mangrove initiative
        - PM KUSUM (solar for farmers)
        - Offshore wind energy
        - Nuclear energy: 100 GW by 2047 target
        - Viability Gap Funding for renewable storage
        - Energy Transition Fund
        TABLE: Initiative | Allocation | Target | Current Status"""
    },
    {
        "num": "10",
        "title": "Financial Sector & Capital Markets",
        "prompt": """Write exhaustive budget chapter:
        - SEBI and market regulatory changes
        - Unified Pension Scheme (UPS) implementation
        - NPS changes
        - GIFT City IFSC expansion
        - Insurance sector: FDI limit raised to 100%
        - PSU Bank capitalisation
        - NABARD and NHB allocation
        - Recapitalisation of NBFCs/Development Banks
        - Gold bond scheme changes
        - DICGC deposit insurance
        - SARFAESI and IBC amendments
        - Financial inclusion: PM Jan Dhan Yojana Phase 2
        TABLE: Measure | Impact | Timeline | Beneficiary"""
    },
    {
        "num": "11",
        "title": "New Announcements — Budget 2026-27",
        "prompt": """List and explain EVERY NEW announcement in Budget 2026-27 that was NOT in previous budgets:
        - New schemes launched (name, objective, outlay, timeline)
        - Existing schemes significantly expanded
        - Tax policy changes
        - Regulatory framework changes
        - International cooperation initiatives
        - State reform incentives

        For EACH new announcement:
        Objective | Outlay | Timeline | Beneficiaries | Exam Relevance | Likely Question

        Include: manufacturing initiatives, Biopharma SHAKTI, semiconductor push,
        National Manufacturing Mission, and all other new Budget 2026-27 schemes."""
    },
    {
        "num": "12",
        "title": "Budget vs Economic Survey — Comparative Analysis",
        "prompt": """Create a detailed comparative analysis:
        TABLE: Topic | Economic Survey Assessment | Budget Response | Alignment? | Gap Analysis

        Cover:
        - Growth projections (Survey says X, Budget assumes Y)
        - Inflation management (Survey warns, Budget provisions)
        - Fiscal consolidation path
        - Employment creation — survey gap vs budget measures
        - Agriculture distress — survey findings vs budget response
        - Infrastructure investment multiplier
        - Digital economy ambitions
        - Climate targets vs climate budget

        Then write: "Does Budget 2026-27 deliver on Economic Survey 2025-26 recommendations?"
        (500-word analytical essay)"""
    },
]


def build_chapter(hb: HandbookBuilder, ch: dict, context: str):
    title = f"Chapter {ch['num']}: {ch['title']}"
    log.info(f"  Building {title} …")

    def content(b: HandbookBuilder):
        # Main content
        b.h2("Detailed Analysis")
        render_text(b, generate(ch["prompt"], context))

        # MCQs
        b.page_break()
        b.h2(f"MCQ Bank — {ch['title']}")
        render_text(b, gen_mcqs(ch['title'], count=40, context=context))

        # Descriptive
        b.page_break()
        b.h2(f"Descriptive Questions — {ch['title']}")
        render_text(b, gen_descriptive_qs(ch['title'], context))

    hb.chapter(title, content)


def build_vol2(context: str = ""):
    vol_info = VOLUMES[2].copy()
    vol_info["vol_num"] = 2
    filepath = str(OUTPUT_DIR / vol_info["filename"])

    log.info(f"📕  Building {vol_info['title']} → {filepath}")
    hb = HandbookBuilder(vol_info, filepath)
    hb.cover()

    # Preface
    def preface(b):
        b.p(
            "This handbook covers <b>Union Budget 2026-27</b> from every angle "
            "relevant to RBI Grade B 2026. The budget was presented by the Finance "
            "Minister on <b>1 February 2026</b>. It targets a fiscal deficit of "
            "<b>4.3% of GDP</b>, total expenditure of <b>₹53.5 lakh crore</b>, "
            "and debt-GDP ratio of <b>55.6%</b>."
        )
        b.tip(
            "Budget questions in RBI Grade B test BOTH numbers AND concepts. "
            "Know every allocation AND the policy rationale behind it."
        )
        b.data_box(
            "Budget 2026-27 Headlines: Total Expenditure ₹53.5L Cr | "
            "Fiscal Deficit 4.3% | Capex ₹11.21L Cr | Zero Tax up to ₹12L income | "
            "Debt-GDP 55.6% | Insurance FDI 100%"
        )
    hb.chapter("Preface & Budget 2026-27 Headlines", preface)

    # Budget at a Glance mega-table
    def budget_glance(b):
        render_text(b, generate(
            """Create the complete BUDGET AT A GLANCE for Union Budget 2026-27.

            Include ALL standard tables:
            1. TABLE: Budget Aggregates — Revenue/Capital split
            2. TABLE: Tax Revenue breakdown (all heads)
            3. TABLE: Non-Tax Revenue breakdown
            4. TABLE: Capital Receipts breakdown
            5. TABLE: Revenue Expenditure vs Capital Expenditure
            6. TABLE: Deficit indicators (Fiscal/Revenue/Primary/Effective Revenue)
            7. TABLE: Financing of Fiscal Deficit
            8. TABLE: Debt position and borrowing schedule
            9. TABLE: State shares in central taxes
            10. TABLE: Year-wise fiscal consolidation roadmap (FY24–FY31)

            After each table, explain every line item in simple language with exam relevance.""",
            context
        ))
    hb.chapter("Budget 2026-27 — Complete Financial Tables", budget_glance)

    # Chapters
    for ch in tqdm(BUDGET_CHAPTERS, desc="Budget chapters"):
        build_chapter(hb, ch, context)

    # EVERY NUMBER IN BUDGET — mega section
    def every_number(b):
        b.tip("This is the SINGLE MOST USEFUL section for last-minute revision before the exam.")
        render_text(b, gen_data_bank("Union Budget 2026-27", context))

        # Additional comprehensive table
        render_text(b, generate(
            """Create a MASTER TABLE of every notable number in Budget 2026-27:
            TABLE: Amount | Scheme/Item | Ministry | Purpose | Exam Importance (H/M/L)

            Include at minimum 150 rows covering:
            - All allocations > ₹5,000 crore
            - All new scheme outlays regardless of size
            - All tax threshold changes
            - All target numbers (beneficiaries, km, units, etc.)
            - All percentage targets (deficit, growth, coverage)""",
            context
        ))
    hb.chapter("EVERY NUMBER in Budget 2026-27 — Master Reference", every_number)

    # 500 MCQs section
    def mcq_bank(b):
        b.p("Comprehensive MCQ bank covering every section of Budget 2026-27.")
        for topic in ["Budget aggregates and fiscal arithmetic",
                      "Tax proposals and revenue measures",
                      "Capital expenditure and infrastructure",
                      "Social sector allocations",
                      "New schemes and announcements"]:
            b.h3(f"► {topic}")
            render_text(b, gen_mcqs(topic, count=80, context=context))
    hb.chapter("MCQ Bank — 500+ Questions on Budget 2026-27", mcq_bank)

    # Descriptive
    def desc_bank(b):
        render_text(b, gen_descriptive_qs(
            "Union Budget 2026-27 — comprehensive — fiscal policy, "
            "allocations, new schemes, tax reforms, capital expenditure strategy, "
            "fiscal consolidation, budget vs economic survey", context
        ))
    hb.chapter("Descriptive Question Bank — 100 Questions", desc_bank)

    # Interview
    def interview_bank(b):
        render_text(b, gen_interview_qs("Union Budget 2026-27", context))
    hb.chapter("Interview Questions — Budget 2026-27", interview_bank)

    log.info("🖨️  Rendering PDF …")
    hb.build()
    log.info(f"✅  Volume 2 saved → {filepath}")
    return filepath


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    from scraper import scrape_budget_highlights
    ctx = scrape_budget_highlights()
    build_vol2(ctx)
