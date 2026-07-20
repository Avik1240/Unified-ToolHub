"""
vol5_schemes.py — Volume 5: Government Schemes Master Handbook
Covers all major Central Government Schemes with full detail, MCQs, and questions.
"""

import logging
from tqdm import tqdm

from config import VOLUMES, OUTPUT_DIR
from pdf_builder import HandbookBuilder
from ai_generator import generate, gen_mcqs, gen_descriptive_qs, gen_interview_qs, gen_scheme_detail
from vol1_economic_survey import render_text

log = logging.getLogger("vol5")

# ─────────────────────────────────────────────────────────────────────────────
#  Scheme categories and schemes
# ─────────────────────────────────────────────────────────────────────────────

SCHEME_CATEGORIES = {
    "Agriculture & Food Security": [
        "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
        "PM Fasal Bima Yojana (PMFBY)",
        "eNAM (National Agriculture Market)",
        "Soil Health Card Scheme",
        "Agriculture Infrastructure Fund (AIF)",
        "PM Kisan Maandhan Yojana (PM-KMY)",
        "Rashtriya Krishi Vikas Yojana (RKVY)",
        "Pradhan Mantri Krishi Sinchai Yojana (PMKSY)",
        "National Food Security Mission (NFSM)",
        "National Horticulture Mission (NHM)",
        "Pradhan Mantri Annadata Aay Sanrakshan Abhiyan (PM-AASHA)",
        "Paramparagat Krishi Vikas Yojana (PKVY) — Natural Farming",
        "Digital Agriculture Mission",
        "Farmer Producer Organisations (FPO) Scheme",
        "One District One Product (ODOP) for Agriculture",
    ],
    "Rural Development": [
        "MGNREGS (Mahatma Gandhi NREGA)",
        "Pradhan Mantri Gram Sadak Yojana (PMGSY)",
        "Pradhan Mantri Awaas Yojana — Gramin (PMAY-G)",
        "Deendayal Antyodaya Yojana — National Rural Livelihood Mission (DAY-NRLM)",
        "Shyama Prasad Mukherji Rurban Mission (SPMRM)",
        "Pradhan Mantri Jan Dhan Yojana (PMJDY)",
        "Saansad Adarsh Gram Yojana (SAGY)",
        "PM Gram Ujala Programme",
        "National Rurban Mission",
    ],
    "Health": [
        "Ayushman Bharat — Pradhan Mantri Jan Arogya Yojana (AB-PMJAY)",
        "Ayushman Bharat Health and Wellness Centres (AB-HWC)",
        "Pradhan Mantri Ayushman Bharat Health Infrastructure Mission (PM-ABHIM)",
        "National Health Mission (NHM)",
        "Rashtriya Swasthya Bima Yojana (RSBY) — legacy",
        "Pradhan Mantri Swasthya Suraksha Yojana (PMSSY) — AIIMS",
        "Mission Indradhanush (Immunisation)",
        "National Nutrition Mission (POSHAN Abhiyaan)",
        "Biopharma SHAKTI (Budget 2026-27)",
        "National Mental Health Programme (NMHP)",
        "Pradhan Mantri TB Mukt Bharat Abhiyaan",
    ],
    "Education & Skill Development": [
        "Samagra Shiksha Abhiyan (SSA)",
        "PM SHRI Schools",
        "NIPUN Bharat Mission",
        "National Education Policy 2020 (NEP 2020)",
        "PM Vidyalaxmi (Higher Education Loans)",
        "National Scholarship Portal (NSP)",
        "Pradhan Mantri Kaushal Vikas Yojana (PMKVY 4.0)",
        "Skill India Mission",
        "Pradhan Mantri Yuva (Youth) Scheme",
        "Anusandhan National Research Foundation (ANRF)",
        "PM eVIDYA",
        "DIKSHA Platform",
        "Kendriya Vidyalaya Sangathan (KVS) expansion",
    ],
    "Women & Child Development": [
        "Mission Shakti (Sambal + Samarthya)",
        "Beti Bachao Beti Padhao (BBBP)",
        "Sukanya Samriddhi Yojana (SSY)",
        "Pradhan Mantri Matru Vandana Yojana (PMMVY)",
        "One Stop Centre (Sakhi) Scheme",
        "PM Poshan Shakti Nirman (Mid-Day Meal)",
        "SAKSHAM (Scheme for Adolescent Girls)",
        "Nari Shakti Puraskar",
        "National Creche Scheme",
        "Ujjwala Yojana (LPG for Women — PMUY)",
    ],
    "Financial Inclusion & Social Security": [
        "Pradhan Mantri Jan Dhan Yojana (PMJDY)",
        "Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY)",
        "Pradhan Mantri Suraksha Bima Yojana (PMSBY)",
        "Atal Pension Yojana (APY)",
        "PM Mudra Yojana (PMMY)",
        "Stand-Up India",
        "PM SVANidhi (Street Vendors)",
        "India Stack (Aadhaar + UPI + DigiLocker + eSign)",
        "Direct Benefit Transfer (DBT)",
        "National Social Assistance Programme (NSAP)",
        "Pradhan Mantri Janjati Adivasi Nyaya Maha Abhiyan (PM-JANMAN)",
    ],
    "MSME & Industry": [
        "PM Vishwakarma Scheme",
        "Credit Guarantee Fund Trust for Micro and Small Enterprises (CGTMSE)",
        "Revised Model Shops and Establishments Act",
        "RAMP (Raising and Accelerating MSME Performance)",
        "ASPIRE (Promotion of Innovation)",
        "Technology Upgradation Fund Scheme (TUFS) — Textiles",
        "Samarth Scheme — Textiles",
        "PM MITRA (Mega Textile Parks)",
        "PLI Scheme (14 sectors)",
        "National Manufacturing Mission (Budget 2026-27)",
        "Semiconductor Mission",
        "India Semiconductor Research Centre (ISRC)",
        "Drone Policy & PLI for Drones",
    ],
    "Infrastructure": [
        "National Infrastructure Pipeline (NIP)",
        "PM Gati Shakti National Master Plan",
        "Bharatmala Pariyojana (Roads)",
        "Sagarmala Programme (Ports)",
        "UDAN Scheme (Regional Connectivity)",
        "Jal Marg Vikas Project (Inland Waterways)",
        "National Railway Plan 2030",
        "Smart Cities Mission",
        "AMRUT 2.0",
        "Housing for All — PM Awaas Yojana (Urban)",
        "SVAMITVA Scheme (Rural Property Rights)",
        "PM Surya Ghar Muft Bijli Yojana",
    ],
    "Digital India & Technology": [
        "Digital India Programme",
        "BharatNet Phase III",
        "IndiaAI Mission",
        "UPI (Unified Payments Interface)",
        "Aadhaar and UIDAI",
        "DigiLocker",
        "e-Sanjeevani (Telemedicine)",
        "GeM (Government e-Marketplace)",
        "ONDC (Open Network for Digital Commerce)",
        "Account Aggregator Framework",
        "Data Empowerment and Protection Architecture (DEPA)",
        "DPDP Act 2023 implementation",
    ],
    "Environment & Climate": [
        "National Clean Air Programme (NCAP)",
        "Green Credit Programme",
        "MISHTI (Mangrove Initiative for Shoreline Habitats)",
        "Amrit Dharohar (Wetland Conservation)",
        "National Green Hydrogen Mission",
        "PM KUSUM (Solar for Farmers)",
        "Faster Adoption of Manufacturing of Hybrid and Electric Vehicles (FAME II/III)",
        "National Action Plan on Climate Change (NAPCC)",
        "Soil Health and Fertility Scheme",
        "National Biopharma Mission",
        "Ek Ped Maa Ke Naam (Tree Plantation)",
        "Carbon Credit Trading Scheme (CCTS)",
    ],
    "Welfare & Social Justice": [
        "PM Awas Yojana (Urban + Rural) — combined",
        "Jal Jeevan Mission",
        "Swachh Bharat Mission (Urban + Rural) Phase II",
        "Pradhan Mantri Ujjwala Yojana (PMUY) 2.0",
        "PM Jan Aushadi Pariyojana",
        "Antyodaya Anna Yojana (AAY)",
        "One Nation One Ration Card (ONORC)",
        "PM Garib Kalyan Anna Yojana (PMGKAY)",
        "Nai Manzil (Minorities Education)",
        "Pradhan Mantri Vaya Vandana Yojana (Senior Citizens Pension)",
    ],
}


def build_vol5(context: str = ""):
    vol_info = VOLUMES[5].copy()
    vol_info["vol_num"] = 5
    filepath = str(OUTPUT_DIR / vol_info["filename"])

    log.info(f"📒  Building {vol_info['title']} → {filepath}")
    hb = HandbookBuilder(vol_info, filepath)
    hb.cover()

    # ── Preface
    def preface(b):
        b.p(
            "This handbook is the <b>most comprehensive government schemes reference</b> "
            "for RBI Grade B 2026. It covers <b>every major Central Government scheme</b> "
            "with full details: ministry, launch year, objective, beneficiaries, "
            "funding pattern, budget allocation, achievements, and exam relevance. "
            "Scheme questions appear heavily in <b>Phase 1 (ESI)</b> and the <b>Interview</b>."
        )
        b.tip(
            "For schemes, memorize: LAUNCH YEAR + MINISTRY + KEY NUMBER + SDG LINK. "
            "These four facts answer 80% of scheme MCQs."
        )
        render_text(b, generate(
            """Create a MASTER SCHEME INDEX for this handbook.
            TABLE: Scheme Name | Category | Ministry | Launch Year | Budget FY27 | SDG Link
            Include all 130+ schemes covered in this handbook.
            Sort alphabetically within each category.""",
            context
        ))
    hb.chapter("Preface & Master Scheme Index", preface)

    # ── Category-wise chapters
    for category, schemes in SCHEME_CATEGORIES.items():
        log.info(f"  Category: {category} ({len(schemes)} schemes)")

        def cat_content(b, cat=category, scheme_list=schemes):
            # Category overview
            b.h2(f"Category Overview: {cat}")
            render_text(b, generate(
                f"""Write a category overview for "{cat}" government schemes:
                1. Total budget allocation for this category in FY27
                2. Key objectives of schemes in this category
                3. SDGs addressed
                4. Key challenges
                5. TABLE: Scheme | Launch Year | Ministry | FY27 Allocation | Beneficiaries
                List all {len(scheme_list)} schemes in this category.""",
                context
            ))

            # Individual scheme entries
            for scheme in tqdm(scheme_list, desc=f"  {cat[:20]}", leave=False):
                b.h3(f"► {scheme}")
                render_text(b, gen_scheme_detail(scheme, context))
                b.rule()

            # Category MCQs
            b.page_break()
            b.h2(f"MCQ Bank — {cat}")
            render_text(b, gen_mcqs(
                f"{cat} schemes: " + ", ".join(scheme_list[:8]),
                count=80, context=context
            ))

        hb.chapter(f"Category: {category}", cat_content)

    # ── New Schemes from Budget 2026-27
    def new_schemes(b):
        render_text(b, generate(
            """Write a dedicated chapter on ALL NEW SCHEMES launched in Budget 2026-27:

            For EACH new scheme:
            SCHEME: <Full Name>
            Ministry: | Launch: Budget 2026-27
            Objective: | Outlay: | Timeline: | Beneficiaries:
            Key Features: (bullet points)
            Economic Survey Linkage:
            SDG Linkage:
            RBI Grade B Relevance:
            5 Expected Questions:

            Cover: National Manufacturing Mission, Biopharma SHAKTI,
            India Semiconductor Research Centre (ISRC), IndiaAI Mission (expanded),
            PM Surya Ghar Muft Bijli Yojana (if new), all other Budget 2026-27 announcements.

            Include 50 MCQs specifically on new Budget 2026-27 schemes.""",
            context
        ))
    hb.chapter("New Schemes Announced in Budget 2026-27", new_schemes)

    # ── Scheme Revision Tracker
    def revision_tracker(b):
        render_text(b, generate(
            """Create a SCHEME REVISION TRACKER for changes made in 2024-25 and 2025-26:

            TABLE: Scheme | Change Made | When | Impact | Old vs New

            Cover changes to: PM-KISAN (any instalment change), PMFBY,
            Ayushman Bharat (expanded to 70+), PMJDY Phase 2,
            PMKVY 4.0 changes, APY age limits, Mudra loan limits,
            PMAY revised targets, and all other modifications.

            Include a "Track Changes" section for top 30 most examined schemes.""",
            context
        ))
    hb.chapter("Scheme Revision Tracker — Changes in 2024-25 & 2025-26", revision_tracker)

    # ── Scheme Comparison Tables
    def comparisons(b):
        render_text(b, generate(
            """Create SCHEME COMPARISON TABLES for commonly confused schemes:

            1. PMJJBY vs PMSBY vs APY — Insurance and pension comparison
            2. PM Awas Yojana Urban vs Rural — differences
            3. PMFBY vs PM-AASHA vs MSP — farmer income support comparison
            4. PMKVY vs Skill India vs ASPIRE — skill schemes
            5. MGNREGA vs PMEGP vs Mudra — employment/self-employment
            6. PM-KISAN vs PM Kisan Maandhan vs PMFBY — farmer schemes
            7. NHM vs PMJAY vs PM-ABHIM — health schemes
            8. Samagra Shiksha vs PM SHRI vs NEP — education schemes
            9. DAY-NRLM vs SHGs vs PMJDY — financial inclusion comparison
            10. NIP vs PM Gati Shakti vs BharatMala vs Sagarmala — infra schemes

            For each comparison: TABLE with all differentiating parameters.""",
            context
        ))
    hb.chapter("Scheme Comparison Tables — Commonly Confused Schemes", comparisons)

    # ── Mega MCQ 1000+
    def mega_mcq(b):
        b.p("1000+ MCQs covering all government schemes at all difficulty levels.")
        for topic in tqdm([
            "Agriculture schemes: PM-KISAN, PMFBY, eNAM, PMKSY",
            "Rural development: MGNREGA, PMGSY, PMAY-G, DAY-NRLM",
            "Health: Ayushman Bharat, NHM, POSHAN, immunisation",
            "Education: Samagra Shiksha, PM SHRI, NEP 2020, NIPUN",
            "Financial inclusion: PMJDY, PMJJBY, PMSBY, APY, Mudra",
            "MSME: PM Vishwakarma, CGTMSE, PLI, PM MITRA",
            "Women and children: Mission Shakti, BBBP, PMMVY, Ujjwala",
            "Infrastructure: PM Gati Shakti, BharatMala, Sagarmala, NIP",
            "Digital India: UPI, IndiaAI, BharatNet, ONDC",
            "Environment: Green Hydrogen, MISHTI, Green Credit, NCAP",
            "New schemes Budget 2026-27",
            "Cross-scheme integrated questions",
        ], desc="MCQ topics"):
            b.h3(f"► {topic}")
            render_text(b, gen_mcqs(topic, count=85, context=context))
    hb.chapter("MEGA MCQ BANK — 1000+ Questions on All Schemes", mega_mcq)

    # ── 300 Descriptive
    def desc_bank(b):
        for cat in list(SCHEME_CATEGORIES.keys())[:6]:
            b.h2(f"► {cat}")
            render_text(b, gen_descriptive_qs(
                f"{cat} government schemes — objectives, achievements, challenges, "
                "budget allocations, recent changes, and policy effectiveness",
                context
            ))
    hb.chapter("Descriptive Question Bank — 300 Questions", desc_bank)

    # ── 200 Interview
    def interview_bank(b):
        for cat in list(SCHEME_CATEGORIES.keys())[:4]:
            b.h2(f"► {cat}")
            render_text(b, gen_interview_qs(
                f"{cat} government schemes — India's welfare architecture and "
                "RBI's role in financial inclusion and scheme implementation",
                context
            ))
    hb.chapter("Interview Question Bank — 200 Questions", interview_bank)

    log.info("🖨️  Rendering PDF …")
    hb.build()
    log.info(f"✅  Volume 5 saved → {filepath}")
    return filepath


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    from scraper import scrape_schemes_pib
    ctx = scrape_schemes_pib()
    build_vol5(ctx)
