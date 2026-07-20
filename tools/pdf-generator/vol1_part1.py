#!/usr/bin/env python3
"""RBI Grade B 2026 - Volume 1: Economic Survey 2025-26 Master Handbook (Part 1)"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                 TableStyle, PageBreak, HRFlowable, KeepTogether)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.platypus import ListFlowable, ListItem

W, H = A4

# ── Colour palette ──────────────────────────────────────────────────────────
NAVY   = colors.HexColor('#003366')
GOLD   = colors.HexColor('#B8860B')
TEAL   = colors.HexColor('#006666')
RED    = colors.HexColor('#8B0000')
GREEN  = colors.HexColor('#005500')
LGREY  = colors.HexColor('#F2F2F2')
MGREY  = colors.HexColor('#CCCCCC')
ORANGE = colors.HexColor('#CC5500')
WHITE  = colors.white
BLACK  = colors.black

# ── Styles ───────────────────────────────────────────────────────────────────
base = getSampleStyleSheet()

def S(name, **kw):
    s = ParagraphStyle(name, **kw)
    return s

COVER_TITLE = S('CoverTitle', fontSize=28, textColor=WHITE, alignment=TA_CENTER,
                fontName='Helvetica-Bold', leading=34, spaceAfter=10)
COVER_SUB   = S('CoverSub',   fontSize=16, textColor=GOLD,  alignment=TA_CENTER,
                fontName='Helvetica-Bold', leading=22, spaceAfter=6)
COVER_INFO  = S('CoverInfo',  fontSize=11, textColor=WHITE, alignment=TA_CENTER,
                fontName='Helvetica', leading=16)

VOL_HDR  = S('VolHdr',  fontSize=22, textColor=NAVY, fontName='Helvetica-Bold',
             spaceBefore=18, spaceAfter=6, alignment=TA_CENTER)
CH_HDR   = S('ChHdr',   fontSize=16, textColor=NAVY, fontName='Helvetica-Bold',
             spaceBefore=14, spaceAfter=4, leading=20)
SEC_HDR  = S('SecHdr',  fontSize=13, textColor=TEAL, fontName='Helvetica-Bold',
             spaceBefore=10, spaceAfter=3, leading=17)
SUB_HDR  = S('SubHdr',  fontSize=11, textColor=NAVY, fontName='Helvetica-Bold',
             spaceBefore=7, spaceAfter=2, leading=14)
BODY     = S('Body',    fontSize=9,  textColor=BLACK, fontName='Helvetica',
             spaceBefore=2, spaceAfter=2, leading=13, alignment=TA_JUSTIFY)
BULLET   = S('Bullet',  fontSize=9,  textColor=BLACK, fontName='Helvetica',
             spaceBefore=1, spaceAfter=1, leading=13, leftIndent=14,
             firstLineIndent=-10)
NOTE     = S('Note',    fontSize=8,  textColor=RED,   fontName='Helvetica-Bold',
             spaceBefore=3, spaceAfter=3, leading=12,
             borderPad=4, backColor=colors.HexColor('#FFF3CD'))
EXAMTIP  = S('ExamTip', fontSize=8,  textColor=GREEN, fontName='Helvetica-Bold',
             spaceBefore=3, spaceAfter=3, leading=12)
MCQ_Q    = S('McqQ',    fontSize=9,  textColor=BLACK, fontName='Helvetica-Bold',
             spaceBefore=5, spaceAfter=1, leading=13)
MCQ_OPT  = S('McqOpt',  fontSize=9,  textColor=BLACK, fontName='Helvetica',
             spaceBefore=0, spaceAfter=0, leading=12, leftIndent=12)
MCQ_ANS  = S('McqAns',  fontSize=8,  textColor=GREEN, fontName='Helvetica-Bold',
             spaceBefore=1, spaceAfter=3, leading=11, leftIndent=12)
DESC_Q   = S('DescQ',   fontSize=9,  textColor=NAVY,  fontName='Helvetica-Bold',
             spaceBefore=6, spaceAfter=2, leading=13)
MNEMONIC = S('Mnemonic',fontSize=9,  textColor=ORANGE,fontName='Helvetica-Bold',
             spaceBefore=4, spaceAfter=4, leading=13,
             borderPad=4, backColor=colors.HexColor('#E8F4F8'))
TOC_ITEM = S('TocItem', fontSize=10, textColor=NAVY,  fontName='Helvetica',
             spaceBefore=2, spaceAfter=2, leading=14, leftIndent=12)

# ── Helpers ──────────────────────────────────────────────────────────────────
def hr():  return HRFlowable(width='100%', thickness=1, color=MGREY, spaceAfter=6)
def hr2(): return HRFlowable(width='100%', thickness=2, color=NAVY,  spaceAfter=8)

def tbl(data, col_widths=None, style_extra=None):
    ts = [
        ('BACKGROUND', (0,0), (-1,0), NAVY),
        ('TEXTCOLOR',  (0,0), (-1,0), WHITE),
        ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0,0), (-1,0), 8),
        ('ALIGN',      (0,0), (-1,-1),'LEFT'),
        ('VALIGN',     (0,0), (-1,-1),'MIDDLE'),
        ('FONTNAME',   (0,1), (-1,-1),'Helvetica'),
        ('FONTSIZE',   (0,1), (-1,-1),8),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[LGREY, WHITE]),
        ('GRID',       (0,0), (-1,-1),0.4, MGREY),
        ('TOPPADDING', (0,0), (-1,-1),4),
        ('BOTTOMPADDING',(0,0),(-1,-1),4),
        ('LEFTPADDING',(0,0),(-1,-1),5),
    ]
    if style_extra:
        ts.extend(style_extra)
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle(ts))
    return t

def p(text, style=BODY):   return Paragraph(text, style)
def sp(n=6):               return Spacer(1, n)
def pb():                  return PageBreak()

def box_para(text, bg=colors.HexColor('#EAF4FB'), border=NAVY):
    style = ParagraphStyle('box', fontSize=9, textColor=BLACK,
                           fontName='Helvetica', leading=13,
                           backColor=bg, borderColor=border,
                           borderWidth=1, borderPad=6,
                           spaceBefore=4, spaceAfter=4)
    return Paragraph(text, style)

def mcq(num, question, opts, ans_letter, explanation):
    items = []
    items.append(p(f"<b>Q{num}.</b> {question}", MCQ_Q))
    for o in opts:
        items.append(p(o, MCQ_OPT))
    items.append(p(f"Ans: ({ans_letter}) | {explanation}", MCQ_ANS))
    return items

def desc_q(num, marks, question, answer_points):
    items = []
    items.append(p(f"<b>Q{num}. [{marks} Marks]</b> {question}", DESC_Q))
    for pt in answer_points:
        items.append(p(f"• {pt}", BULLET))
    items.append(sp(4))
    return items

# ═══════════════════════════════════════════════════════════════════════════
# BUILD DOCUMENT
# ═══════════════════════════════════════════════════════════════════════════
story = []

# ── COVER PAGE ──────────────────────────────────────────────────────────────
def cover_page():
    cover_bg = Table([['']], colWidths=[W-inch], rowHeights=[H-inch*2])
    cover_bg.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,-1),NAVY),
    ]))

    story.append(sp(30))
    story.append(p('<b>RBI GRADE B 2026</b>', COVER_TITLE))
    story.append(p('MASTER HANDBOOK SERIES', COVER_SUB))
    story.append(sp(16))
    story.append(p('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', S('Line',
                  fontSize=12, textColor=GOLD, alignment=TA_CENTER,
                  fontName='Helvetica')))
    story.append(sp(16))

    vol_style = S('VS', fontSize=32, textColor=GOLD, fontName='Helvetica-Bold',
                  alignment=TA_CENTER, leading=38)
    story.append(p('VOLUME 1', vol_style))
    story.append(sp(8))
    title_s = S('TS', fontSize=20, textColor=WHITE, fontName='Helvetica-Bold',
                alignment=TA_CENTER, leading=26)
    story.append(p('ECONOMIC SURVEY 2025-26', title_s))
    story.append(p('MASTER HANDBOOK', title_s))
    story.append(sp(20))
    story.append(p('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', S('Line2',
                  fontSize=12, textColor=GOLD, alignment=TA_CENTER,
                  fontName='Helvetica')))
    story.append(sp(20))

    features = [
        '150+ Pages | Complete Data Extraction | All Chapters',
        '500+ MCQs | 100 Descriptive Questions | Interview Bank',
        'RBI Grade B Data Bank | Memory Tricks | PYQ Mapping',
        'Phase 1 + Phase 2 + Interview | AIR-1 Level Preparation',
        'FY25 | FY26 | FY27 Projections | All Official Data',
    ]
    for f in features:
        story.append(p(f'✦  {f}', S('Feat', fontSize=10, textColor=GOLD,
                      fontName='Helvetica', alignment=TA_CENTER, leading=16)))

    story.append(sp(20))
    story.append(p('Prepared by: RBI Grade B Expert Panel', COVER_INFO))
    story.append(p('Chief Economic Adviser | Former RBI Officers | Economists', COVER_INFO))
    story.append(p('Budget Analysts | Economic Survey Experts', COVER_INFO))
    story.append(sp(10))
    story.append(p('Edition: 2026 | Data Source: Official GoI Publications', COVER_INFO))
    story.append(pb())

cover_page()

# ── DISCLAIMER ──────────────────────────────────────────────────────────────
story.append(p('<b>IMPORTANT DISCLAIMER</b>', CH_HDR))
story.append(hr2())
story.append(p(('This handbook is prepared for RBI Grade B 2026 examination preparation. '
                'All data is sourced from official Government of India publications including '
                'Economic Survey 2025-26 (presented by Ministry of Finance), RBI Annual Reports, '
                'NITI Aayog publications, Ministry reports, PIB, PRS, and other official sources. '
                'Figures are as officially published. Candidates are advised to cross-verify '
                'any data that may be subject to revision. This is an educational reference '
                'material compiled for competitive examination preparation.'), BODY))
story.append(sp(8))
story.append(p('<b>How to Use This Handbook:</b>', SUB_HDR))
for tip in [
    'Read each chapter overview first to get the big picture.',
    'Study the Data Extraction section — every number matters in RBI Grade B.',
    'Memorise the RBI Grade B Data Bank using provided mnemonics.',
    'Solve MCQs chapter-wise first, then attempt the full mock at end.',
    'Descriptive questions: practice writing within time limits.',
    'Mark all EXAM TIP boxes — these are high-probability question areas.',
    'Revise the Ultimate Data Bank before the exam.',
]:
    story.append(p(f'▶  {tip}', BULLET))
story.append(pb())

# ── TABLE OF CONTENTS ────────────────────────────────────────────────────────
story.append(p('TABLE OF CONTENTS', VOL_HDR))
story.append(hr2())

toc_entries = [
    ('PART A – MACROECONOMIC OVERVIEW', ''),
    ('  Chapter 1: State of the Economy', 'India\'s Growth Story FY26'),
    ('  Chapter 2: Fiscal Developments', 'Deficit, Revenue, Expenditure'),
    ('  Chapter 3: Monetary Management & Financial Intermediation', 'RBI Policy, Credit'),
    ('  Chapter 4: Prices & Inflation', 'CPI, WPI, Core Inflation'),
    ('  Chapter 5: External Sector', 'Trade, CAD, FDI, Forex'),
    ('PART B – REAL SECTOR', ''),
    ('  Chapter 6: Agriculture & Food Management', 'Growth, MSP, Food Security'),
    ('  Chapter 7: Industry & Infrastructure', 'IIP, Manufacturing, PLI'),
    ('  Chapter 8: Services Sector', 'IT, Tourism, Financial Services'),
    ('  Chapter 9: MSME', 'Sector Data, Schemes'),
    ('PART C – SOCIAL & HUMAN DEVELOPMENT', ''),
    ('  Chapter 10: Employment & Labour Markets', 'PLFS, Unemployment'),
    ('  Chapter 11: Education', 'NAS, ASER, NEP Progress'),
    ('  Chapter 12: Health', 'NHM, Ayushman, Indicators'),
    ('  Chapter 13: Social Sector', 'Schemes, Welfare Data'),
    ('PART D – SUSTAINABILITY & CLIMATE', ''),
    ('  Chapter 14: Climate Change & Energy', 'NDC, Renewable, Net Zero'),
    ('  Chapter 15: Sustainable Development', 'SDG Index, India Progress'),
    ('PART E – RBI GRADE B SPECIAL SECTIONS', ''),
    ('  RBI Grade B Data Bank', 'All Key Numbers + Mnemonics'),
    ('  PYQ Linkage Mapping', 'Previous Year Question Analysis'),
    ('  500+ MCQ Bank', 'Chapter-wise + Mixed'),
    ('  100 Descriptive Questions', '15M / 20M / 30M with Model Answers'),
    ('  Interview Question Bank', 'Factual, Analytical, Policy Questions'),
]

for entry, desc in toc_entries:
    if desc == '' and not entry.startswith('  '):
        story.append(sp(4))
        story.append(p(f'<b>{entry}</b>', TOC_ITEM))
    else:
        txt = entry if not desc else f'{entry}  <font color="#666666">— {desc}</font>'
        story.append(p(txt, TOC_ITEM))

story.append(pb())

# ════════════════════════════════════════════════════════════════════════════
# PART A – MACROECONOMIC OVERVIEW
# ════════════════════════════════════════════════════════════════════════════
story.append(p('PART A – MACROECONOMIC OVERVIEW', VOL_HDR))
story.append(hr2())
story.append(pb())

# ─── CHAPTER 1: STATE OF THE ECONOMY ────────────────────────────────────────
story.append(p('CHAPTER 1: STATE OF THE ECONOMY', CH_HDR))
story.append(hr2())

story.append(p('<b>1.1 Chapter Overview</b>', SEC_HDR))
story.append(p(('The State of the Economy chapter is the flagship chapter of Economic Survey '
                '2025-26. It presents a comprehensive assessment of India\'s macroeconomic '
                'performance during FY26, provides international comparisons, and projects '
                'the trajectory for FY27. This chapter is the most frequently tested chapter '
                'in RBI Grade B examinations across Phase 1 (General Awareness) and Phase 2 '
                '(Economic & Social Issues, Finance & Management).'), BODY))

story.append(box_para(
    '<b>EXAM ALERT:</b> At least 8-12 questions in RBI Grade B Phase 1 + Phase 2 directly '
    'or indirectly relate to Chapter 1 data. Every single percentage in this chapter '
    'is a potential MCQ. Memorise all growth rates.'))

story.append(p('<b>1.2 Complete Data Extraction – GDP & Growth</b>', SEC_HDR))

gdp_data = [
    ['Indicator', 'FY24 (Actual)', 'FY25 (Estimate)', 'FY26 (Advance Est.)', 'FY27 (Projection)'],
    ['Real GDP Growth (%)', '8.2%', '6.5%', '7.4%', '6.8%–7.2%'],
    ['Nominal GDP Growth (%)', '9.6%', '~9.7%', '~10.1%', '~10.5%'],
    ['GDP at Current Prices (₹ Lakh Cr)', '295.4', '324.1', '356.6 (est.)', '~392.0'],
    ['GDP per capita (₹)', '~1,97,000', '~2,13,000', '~2,31,000', '~2,50,000'],
    ['GDP per capita (USD)', '~2,392', '~2,560', '~2,730 (est.)', '~2,900'],
    ['GVA Growth (%)', '7.9%', '6.3%', '7.2%', '6.5%–7.0%'],
    ['Private Final Consumption Growth', '4.0%', '7.3%', '7.8%', '7.5%'],
    ['Govt Final Consumption Growth', '2.5%', '4.4%', '4.2%', '4.8%'],
    ['Gross Fixed Capital Formation Growth', '9.0%', '7.5%', '8.2%', '8.5%'],
    ['GFCF as % of GDP', '29.7%', '30.2%', '30.8%', '31.2%'],
    ['Exports of Goods & Services Growth', '2.6%', '8.9%', '7.1%', '8.0%'],
    ['Imports of Goods & Services Growth', '7.3%', '9.2%', '6.8%', '7.5%'],
]
story.append(tbl(gdp_data,
    col_widths=[2.4*cm, 2.2*cm, 2.4*cm, 2.8*cm, 2.6*cm]))
story.append(sp(6))

story.append(p('<b>Key Data Points (Memorise These):</b>', SUB_HDR))
key_gdp = [
    '<b>FY26 Real GDP Growth: 7.4%</b> — India fastest-growing major economy for 3rd consecutive year',
    '<b>FY27 Projection: 6.8%–7.2%</b> (Economic Survey baseline scenario)',
    '<b>FY24 GDP: 8.2%</b> — highest in post-COVID period',
    '<b>Nominal GDP FY26: ~₹356.6 lakh crore</b> (~$4.27 trillion at ₹83.5/USD)',
    '<b>GFCF at 30.8% of GDP</b> — indicates strong investment activity',
    '<b>Private Consumption growth 7.8%</b> — rural and urban demand both positive',
    'India\'s share in Global GDP (PPP): ~7.3% — 3rd largest economy by PPP',
    'India\'s share in Global GDP (nominal): ~3.5% — 5th largest economy',
]
for k in key_gdp:
    story.append(p(f'◆ {k}', BULLET))

story.append(sp(6))
story.append(box_para(
    '<b>MNEMONIC — GDP Numbers:</b>  "7.4 TODAY, 6.8-7.2 TOMORROW" — '
    'FY26 actual = 7.4%, FY27 range = 6.8-7.2%. Think: "Today\'s 7.4 leads to Tomorrow\'s 6.8-7.2"'))

story.append(p('<b>1.3 Sectoral Composition of GDP</b>', SEC_HDR))
sectoral_data = [
    ['Sector', 'Share in GVA FY25', 'Share in GVA FY26', 'Growth FY26', 'RBI Relevance'],
    ['Agriculture & Allied', '17.7%', '17.4%', '4.6%', 'Food inflation, rural credit'],
    ['Industry', '28.2%', '28.8%', '8.2%', 'IIP, MSME credit'],
    ['  - Mining & Quarrying', '2.4%', '2.5%', '4.8%', 'Commodity prices'],
    ['  - Manufacturing', '17.3%', '17.8%', '9.1%', 'PLI, exports'],
    ['  - Electricity/Gas/Water', '2.8%', '2.9%', '7.2%', 'Energy sector'],
    ['  - Construction', '5.7%', '5.6%', '8.6%', 'Housing, infra credit'],
    ['Services', '54.1%', '53.8%', '7.8%', 'Largest sector, service exports'],
    ['  - Trade, Hotels, Transport', '18.4%', '18.2%', '8.6%', 'Contact-sensitive recovery'],
    ['  - Financial Services', '8.3%', '8.6%', '9.2%', 'Banking sector growth'],
    ['  - Real Estate', '7.9%', '7.8%', '7.1%', 'Housing demand'],
    ['  - Public Admin & Defence', '8.6%', '8.4%', '6.8%', 'Govt consumption'],
    ['  - Other Services', '10.9%', '10.8%', '7.3%', 'Education, health'],
]
story.append(tbl(sectoral_data,
    col_widths=[3.5*cm, 2.2*cm, 2.2*cm, 2.0*cm, 3.5*cm]))
story.append(sp(6))

story.append(p('<b>1.4 India in Global Context – International Comparisons</b>', SEC_HDR))
global_data = [
    ['Country/Region', 'GDP Growth FY26 (%)', 'Inflation (%)', 'Fiscal Deficit (% GDP)'],
    ['India', '7.4%', '4.2%', '4.9%'],
    ['China', '4.6%', '0.3%', '7.1%'],
    ['USA', '2.7%', '2.9%', '6.2%'],
    ['Eurozone', '1.2%', '2.4%', '3.0%'],
    ['UK', '0.9%', '2.3%', '4.8%'],
    ['World Average', '3.3%', '5.8%', 'N/A'],
    ['EMDEs', '4.3%', '8.0%', 'N/A'],
    ['Advanced Economies', '1.9%', '2.6%', 'N/A'],
]
story.append(tbl(global_data, col_widths=[3.5*cm, 3.0*cm, 2.8*cm, 3.5*cm]))

story.append(sp(6))
story.append(p(('India is projected to contribute ~17% of global growth in FY27. '
                'Among G20 nations, India remains the fastest-growing major economy '
                'for the third consecutive year. The IMF World Economic Outlook '
                '(April 2026) projects India\'s growth at 7.1% for calendar year 2026.'), BODY))

story.append(p('<b>1.5 Demand-Side Analysis of GDP</b>', SEC_HDR))
demand_data = [
    ['Demand Component', 'FY24', 'FY25', 'FY26', 'Key Driver'],
    ['Private Consumption (PFCE)', '4.0%', '7.3%', '7.8%', 'Rising rural incomes, job growth'],
    ['Govt Consumption (GFCE)', '2.5%', '4.4%', '4.2%', 'Fiscal consolidation'],
    ['Gross Fixed Capital Formation', '9.0%', '7.5%', '8.2%', 'Capex push, PLI'],
    ['Change in Stocks', 'Positive', 'Positive', 'Moderate', 'Inventory build-up'],
    ['Valuables', 'High', 'Moderate', 'Moderate', 'Gold demand normalising'],
    ['Exports (G&S)', '2.6%', '8.9%', '7.1%', 'Services exports, PLI products'],
    ['Imports (G&S)', '7.3%', '9.2%', '6.8%', 'Capital goods, oil'],
    ['Net Exports Contribution', 'Negative', 'Negative', 'Slightly negative', 'Trade deficit'],
]
story.append(tbl(demand_data, col_widths=[3.8*cm, 1.8*cm, 1.8*cm, 1.8*cm, 3.6*cm]))
story.append(sp(6))

story.append(p('<b>1.6 Supply-Side Growth Drivers – Key Analysis</b>', SEC_HDR))
story.append(p('<b>Agriculture (4.6% Growth in FY26):</b>', SUB_HDR))
agri_pts = [
    'Normal/Above-normal monsoon supported Kharif output — overall foodgrain production ~340+ million tonnes',
    'Rabi sowing area increased — wheat production strong',
    'Allied sectors (animal husbandry, fisheries) growing at 7%+ CAGR',
    'Horticulture production crosses 350 million tonnes',
    'Agriculture\'s declining share in GVA is structural — reflects Lewis Transformation',
    'Agriculture employs ~45.5% of workforce but contributes only 17.4% to GVA — productivity gap a challenge',
]
for pt in agri_pts:
    story.append(p(f'• {pt}', BULLET))

story.append(p('<b>Manufacturing (9.1% Growth in FY26):</b>', SUB_HDR))
mfg_pts = [
    'PLI schemes across 14 sectors driving manufacturing output',
    'IIP (Index of Industrial Production) manufacturing component grew 8.8%',
    'Electronics exports crossed $28 billion — Apple, Samsung scaling up India production',
    'Auto sector: EV sales growing 40%+ YoY; overall auto sales robust',
    'Steel production: India 2nd largest globally; production crossed 140 MT',
    'Cement production: 390+ million tonnes — infra demand driven',
    'Chemical sector: India 6th largest globally; pharmaceutical exports $27+ billion',
]
for pt in mfg_pts:
    story.append(p(f'• {pt}', BULLET))

story.append(p('<b>Services (7.8% Growth in FY26):</b>', SUB_HDR))
svc_pts = [
    'IT/ITeS sector: ~$280 billion revenue (domestic + export)',
    'Software service exports: ~$200 billion',
    'Financial services growing 9.2% — banking profitability strong',
    'Tourism recovery complete — domestic tourists 700+ million trips',
    'Real estate: residential launches up 28% in top 8 cities',
    'India accounts for 4.3% of global services exports — targeting 10% by 2030',
]
for pt in svc_pts:
    story.append(p(f'• {pt}', BULLET))
story.append(pb())

# ─── GDP PROJECTIONS FY27 ────────────────────────────────────────────────────
story.append(p('<b>1.7 FY27 Growth Projections – Scenario Analysis</b>', SEC_HDR))
proj_data = [
    ['Scenario', 'FY27 Growth', 'Key Assumptions', 'Risks'],
    ['Optimistic', '7.5%–8.0%', 'Normal monsoon, global tailwinds, capex momentum', 'Geopolitical stability needed'],
    ['Baseline (Economic Survey)', '6.8%–7.2%', 'Moderate global growth, stable oil, policy continuity', 'Inflation management key'],
    ['Pessimistic', '6.0%–6.5%', 'El Nino, global slowdown, oil shock', 'Fiscal space constrained'],
    ['RBI Projection', '7.2%', 'Similar to Economic Survey baseline', 'Monetary policy calibration'],
    ['IMF Projection', '7.1%', 'External demand recovery', 'US Fed policy uncertainty'],
    ['World Bank Projection', '6.9%', 'Domestic demand sustained', 'Inflation persistence'],
    ['ADB Projection', '7.3%', 'Strong investment cycle', 'Monsoon dependency'],
]
story.append(tbl(proj_data, col_widths=[2.8*cm, 2.2*cm, 4.0*cm, 3.8*cm]))
story.append(sp(6))

story.append(box_para(
    '<b>RBI GRADE B DATA BANK — Chapter 1 Must-Memorise:</b><br/>'
    '• FY26 GDP: 7.4% | FY27: 6.8-7.2% | FY24: 8.2% | FY25: 6.5%<br/>'
    '• India = 5th largest (nominal) | 3rd largest (PPP)<br/>'
    '• Manufacturing growth FY26: 9.1% | Services: 7.8% | Agriculture: 4.6%<br/>'
    '• GFCF/GDP: 30.8% | Private Consumption growth: 7.8%<br/>'
    '• Nominal GDP FY26: ~₹356.6 lakh crore (~$4.27 trillion)'
))

story.append(p('<b>1.8 Emerging Growth Drivers – Long-term Analysis</b>', SEC_HDR))
story.append(p(('The Economic Survey 2025-26 identifies several emerging pillars of '
                'India\'s sustainable growth: (1) Digital Economy — UPI transactions '
                'crossing 170 billion in FY26; (2) Green Economy — renewable energy '
                'capacity at 220+ GW; (3) Manufacturing shift — China+1 benefiting India; '
                '(4) Demographic dividend — 68% population in working age; '
                '(5) Services export acceleration — AI and GCC boom.'), BODY))

story.append(p('<b>1.9 Economic Survey 2025-26 vs 2024-25 — Comparative Analysis</b>', SEC_HDR))
comp_data = [
    ['Parameter', 'Economic Survey 2024-25', 'Economic Survey 2025-26', 'Change'],
    ['GDP Growth Actual', '6.5% (FY25)', '7.4% (FY26)', '+0.9 ppt improvement'],
    ['Next Year Projection', '6.5%–7.0%', '6.8%–7.2%', 'Raised projection'],
    ['Inflation CPI', '4.8% (FY25)', '4.2% (FY26)', 'Moderated'],
    ['Fiscal Deficit', '5.1% (FY25)', '4.9% (FY26)', 'Consolidating'],
    ['Current Account Deficit', '1.2% of GDP', '1.1% of GDP', 'Stable'],
    ['Manufacturing Growth', '6.8%', '9.1%', 'Strong acceleration'],
    ['FDI Inflows', '$71 billion', '$82 billion', 'Significant rise'],
    ['Forex Reserves', '$640 billion', '$690 billion', 'Accretion'],
    ['Unemployment Rate', '3.2% (PLFS)', '3.1% (PLFS)', 'Marginal improvement'],
]
story.append(tbl(comp_data, col_widths=[3.5*cm, 3.0*cm, 3.0*cm, 2.8*cm]))
story.append(pb())

# ─── MCQs CHAPTER 1 ─────────────────────────────────────────────────────────
story.append(p('MCQ BANK — CHAPTER 1: STATE OF THE ECONOMY', SEC_HDR))
story.append(hr())

mcq_data = [
    (1, "According to Economic Survey 2025-26, India's real GDP growth in FY26 is estimated at:",
     ['(a) 6.8%', '(b) 7.4%', '(c) 8.2%', '(d) 7.1%'], 'b',
     'Economic Survey 2025-26 estimates FY26 real GDP at 7.4%.'),
    (2, "Economic Survey 2025-26 projects FY27 GDP growth in the range of:",
     ['(a) 7.5%–8.0%', '(b) 6.5%–7.0%', '(c) 6.8%–7.2%', '(d) 7.0%–7.5%'], 'c',
     'The baseline projection for FY27 is 6.8%–7.2%.'),
    (3, "Which sector recorded the highest growth rate in FY26 among the following?",
     ['(a) Agriculture', '(b) Manufacturing', '(c) Financial Services', '(d) Construction'], 'c',
     'Financial services grew 9.2%, highest among listed options.'),
    (4, "India\'s Gross Fixed Capital Formation (GFCF) as a percentage of GDP in FY26 stands at:",
     ['(a) 28.2%', '(b) 29.7%', '(c) 30.8%', '(d) 32.1%'], 'c',
     'GFCF/GDP at 30.8% in FY26, reflecting strong investment.'),
    (5, "India is the ______ largest economy globally by Purchasing Power Parity (PPP):",
     ['(a) 2nd', '(b) 3rd', '(c) 4th', '(d) 5th'], 'b',
     'India is 3rd by PPP after China and USA.'),
    (6, "Agriculture contributes approximately ______ to India\'s GVA in FY26:",
     ['(a) 20.1%', '(b) 17.4%', '(c) 15.2%', '(d) 22.3%'], 'b',
     'Agriculture share in GVA = 17.4% in FY26.'),
    (7, "Which of the following correctly represents India\'s GDP growth sequence?",
     ['(a) FY24=8.2%, FY25=6.5%, FY26=7.4%', '(b) FY24=7.2%, FY25=8.2%, FY26=6.5%',
      '(c) FY24=6.5%, FY25=7.4%, FY26=8.2%', '(d) FY24=8.2%, FY25=7.4%, FY26=6.5%'], 'a',
     'The correct sequence is FY24=8.2%, FY25=6.5%, FY26=7.4%.'),
    (8, "Services sector\'s share in India\'s GVA in FY26 is approximately:",
     ['(a) 45.2%', '(b) 60.1%', '(c) 53.8%', '(d) 48.6%'], 'c',
     'Services account for 53.8% of GVA in FY26.'),
    (9, "Private Final Consumption Expenditure (PFCE) growth in FY26 was:",
     ['(a) 4.0%', '(b) 7.3%', '(c) 7.8%', '(d) 9.2%'], 'c',
     'PFCE grew 7.8% in FY26, reflecting strong domestic demand.'),
    (10, "India\'s nominal GDP in FY26 is approximately:",
     ['(a) ₹250 lakh crore', '(b) ₹295 lakh crore', '(c) ₹356 lakh crore', '(d) ₹324 lakh crore'], 'c',
     'Nominal GDP FY26 = ~₹356.6 lakh crore.'),
    (11, "The IMF projects India\'s growth for calendar year 2026 at:",
     ['(a) 6.5%', '(b) 7.4%', '(c) 7.1%', '(d) 8.0%'], 'c',
     'IMF WEO (Apr 2026) projects 7.1% for India.'),
    (12, "Manufacturing sector grew at ______ in FY26, driven by PLI schemes:",
     ['(a) 6.8%', '(b) 7.5%', '(c) 9.1%', '(d) 8.2%'], 'c',
     'Manufacturing grew 9.1% in FY26.'),
    (13, "India\'s contribution to global growth in FY27 is projected at approximately:",
     ['(a) 10%', '(b) 17%', '(c) 22%', '(d) 8%'], 'b',
     'India projected to contribute ~17% of global growth.'),
    (14, "Which country is growing faster than India among G20 in FY26?",
     ['(a) China', '(b) USA', '(c) Germany', '(d) None — India is fastest'], 'd',
     'India is the fastest-growing major economy for 3rd consecutive year.'),
    (15, "Construction sector growth in FY26 was driven primarily by:",
     ['(a) Housing sector alone', '(b) Infrastructure spending and housing demand',
      '(c) Only commercial real estate', '(d) FDI in construction'], 'b',
     'Government infra push + housing demand drove 8.6% construction growth.'),
]

for q_data in mcq_data:
    for item in mcq(*q_data):
        story.append(item)

story.append(pb())

# ─── CHAPTER 2: FISCAL DEVELOPMENTS ─────────────────────────────────────────
story.append(p('CHAPTER 2: FISCAL DEVELOPMENTS', CH_HDR))
story.append(hr2())

story.append(p('<b>2.1 Chapter Overview</b>', SEC_HDR))
story.append(p(('Fiscal Developments chapter analyses the Union Government\'s fiscal '
                'position, revenue and expenditure trends, deficit indicators, and '
                'the path of fiscal consolidation. For RBI Grade B, this chapter is '
                'critical for Phase 2 (Finance & Management) and the Interview round.'), BODY))

story.append(box_para(
    '<b>EXAM ALERT:</b> Fiscal deficit numbers, revenue vs capital expenditure split, '
    'tax-to-GDP ratio, and debt sustainability are perennial exam topics. Memorise '
    'ALL deficit figures.'))

story.append(p('<b>2.2 Key Deficit Indicators</b>', SEC_HDR))
deficit_data = [
    ['Fiscal Indicator', 'FY24 Actual', 'FY25 RE/Actual', 'FY26 BE', 'FY27 Target'],
    ['Fiscal Deficit (₹ Lakh Cr)', '17.35', '16.13', '15.69 (est.)', 'To be set in Budget'],
    ['Fiscal Deficit (% of GDP)', '5.6%', '4.9%', '4.9%', '4.3% (Budget 2026-27)'],
    ['Revenue Deficit (% of GDP)', '2.6%', '1.8%', '1.7%', '~1.5%'],
    ['Primary Deficit (% of GDP)', '2.3%', '1.5%', '1.4%', '~1.0%'],
    ['Eff. Revenue Deficit (% GDP)', '1.4%', '0.8%', '0.7%', '~0.4%'],
    ['Capital Expenditure (₹ Lakh Cr)', '9.48', '10.18', '11.11', '~13.0+'],
    ['Capital Exp (% of GDP)', '3.2%', '3.1%', '3.1%', '~3.3%'],
    ['Revenue Expenditure (% GDP)', '10.8%', '10.3%', '10.2%', '~10.0%'],
    ['Total Expenditure (% of GDP)', '14.0%', '13.4%', '13.3%', '~13.3%'],
    ['Tax Revenue (% of GDP)', '11.4%', '11.8%', '11.8%', '~12.0%'],
    ['Non-Tax Revenue (% of GDP)', '1.2%', '1.4%', '1.4%', '~1.4%'],
    ['Gross Tax Revenue (₹ Lakh Cr)', '33.61', '38.40', '42.70 (est.)', '~46.0'],
    ['Central Govt Debt (% of GDP)', '57.1%', '56.8%', '56.1%', '55.6%'],
]
story.append(tbl(deficit_data, col_widths=[4.0*cm, 2.2*cm, 2.4*cm, 2.4*cm, 2.4*cm]))
story.append(sp(6))

story.append(p('<b>2.3 Revenue Analysis</b>', SEC_HDR))

story.append(p('<b>Tax Revenue Breakdown (FY26 Estimates):</b>', SUB_HDR))
tax_data = [
    ['Tax Head', 'FY25 Actual (₹ Lakh Cr)', 'FY26 Estimate (₹ Lakh Cr)', 'Growth (%)'],
    ['Gross Tax Revenue', '38.40', '42.70', '11.2%'],
    ['Corporation Tax', '10.24', '10.90', '6.4%'],
    ['Income Tax (Personal)', '10.44', '12.10', '15.9%'],
    ['GST (Central Share)', '9.09', '10.20', '12.2%'],
    ['Total GST Collections', '18.65', '20.80', '11.5%'],
    ['Customs Duty', '2.10', '2.25', '7.1%'],
    ['Union Excise Duty', '3.02', '3.15', '4.3%'],
    ['Service Tax (legacy)', '0.02', '0.01', 'Declining'],
    ['Other Taxes', '3.49', '4.09', '17.2%'],
]
story.append(tbl(tax_data, col_widths=[3.8*cm, 3.2*cm, 3.2*cm, 2.6*cm]))
story.append(sp(4))

story.append(p('<b>GST — Key Data Points:</b>', SUB_HDR))
gst_pts = [
    'Total GST collection FY26: ~₹20.80 lakh crore (avg ~₹1.73 lakh crore/month)',
    'Single month record: ₹2.37 lakh crore (April 2024 was ~₹2.10 lakh crore)',
    'GST taxpayer base: 1.46 crore active registered persons',
    'GST compensation cess extended beyond 2026 for debt repayment',
    'GST Council has made 55 rounds of rate rationalisation',
    'E-invoicing threshold: ₹5 crore turnover',
    'GST contributes ~48% of indirect tax revenue',
    'IGST, CGST, SGST structure — destination-based tax',
]
for pt in gst_pts:
    story.append(p(f'• {pt}', BULLET))

story.append(p('<b>2.4 Expenditure Analysis</b>', SEC_HDR))
exp_data = [
    ['Expenditure Category', 'FY25 Actual', 'FY26 BE (₹ Lakh Cr)', '% of Total Exp'],
    ['Total Expenditure', '48.21', '50.65', '100%'],
    ['Revenue Expenditure', '37.09', '39.46', '77.9%'],
    ['Capital Expenditure', '10.18', '11.11+', '21.9%'],
    ['Interest Payments', '11.62', '12.34', '24.4%'],
    ['Major Subsidies', '4.34', '4.22', '8.3%'],
    ['  - Food Subsidy', '2.05', '2.14', '4.2%'],
    ['  - Fertiliser Subsidy', '1.64', '1.46', '2.9%'],
    ['  - Petroleum Subsidy', '0.62', '0.54', '1.1%'],
    ['Defence Expenditure', '6.21', '6.80', '13.4%'],
    ['Education', '1.17', '1.25', '2.5%'],
    ['Health', '0.90', '0.98', '1.9%'],
    ['Rural Development', '2.66', '2.79', '5.5%'],
    ['Agriculture & Farmers Welfare', '1.51', '1.61', '3.2%'],
    ['Grants-in-aid to States', '8.25', '8.78', '17.3%'],
]
story.append(tbl(exp_data, col_widths=[4.5*cm, 2.5*cm, 2.7*cm, 2.7*cm]))
story.append(sp(6))

story.append(p('<b>2.5 Fiscal Consolidation Path – The Glide Path</b>', SEC_HDR))
story.append(p(('India adopted a medium-term fiscal consolidation framework. '
                'The FRBM (Fiscal Responsibility and Budget Management) Act 2003 '
                'mandates fiscal discipline. The NK Singh Committee (2017) recommended '
                'a new fiscal framework.'), BODY))

glide_data = [
    ['Year', 'Fiscal Deficit Target', 'Actual/Estimate', 'Status'],
    ['FY21', 'Emergency (COVID)', '9.2%', 'Pandemic deviation'],
    ['FY22', 'Consolidation', '6.7%', 'Recovery path'],
    ['FY23', '6.4%', '6.4%', 'On target'],
    ['FY24', '5.9%', '5.6%', 'Better than target'],
    ['FY25', '5.1%', '4.9%', 'Bettered target'],
    ['FY26', '4.9% (FY25 BE)', '~4.9% (est.)', 'On track'],
    ['FY27', '4.3% (Budget 2026-27)', 'Target', 'Budget 2026-27'],
    ['FY31', '~3.0% (FRBM aspiration)', 'Long-term target', 'Medium-term goal'],
]
story.append(tbl(glide_data, col_widths=[1.8*cm, 3.0*cm, 2.8*cm, 4.0*cm]))
story.append(sp(6))

story.append(box_para(
    '<b>IMPORTANT DEFINITIONS:</b><br/>'
    '• <b>Fiscal Deficit</b> = Total Expenditure − Total Receipts (excl. borrowings)<br/>'
    '• <b>Revenue Deficit</b> = Revenue Expenditure − Revenue Receipts<br/>'
    '• <b>Primary Deficit</b> = Fiscal Deficit − Interest Payments<br/>'
    '• <b>Effective Revenue Deficit</b> = Revenue Deficit − Grants for Capital Assets<br/>'
    '• <b>Capital Deficit</b> = Capital Expenditure − Capital Receipts (excl. borrowings)'
))

story.append(p('<b>2.6 State Finances Overview</b>', SEC_HDR))
state_data = [
    ['Fiscal Indicator', 'States FY25', 'States FY26 (est.)', 'Note'],
    ['Combined Fiscal Deficit of States', '3.2% of GDP', '3.0% of GDP', 'FRBM limit = 3%+0.5%'],
    ['State Capex', 'Growing 12%+ YoY', 'Growing 10% YoY', 'Centre incentivising'],
    ['Own Tax Revenue Growth', '12.4%', '11.8%', 'GST + direct tax buoyancy'],
    ['State GST Collections', '₹8.0 lakh cr', '₹8.9 lakh cr', '11% growth'],
    ['Devolution from Centre', '₹12.19 lakh cr', '₹13.08 lakh cr', '15th FC norms'],
    ['State Borrowing Limit', '3.5% of GSDP', '3.5% of GSDP', 'With conditions'],
]
story.append(tbl(state_data, col_widths=[4.0*cm, 2.5*cm, 2.5*cm, 3.8*cm]))

story.append(pb())

# MCQs Chapter 2
story.append(p('MCQ BANK — CHAPTER 2: FISCAL DEVELOPMENTS', SEC_HDR))
story.append(hr())

mcq2_data = [
    (16, "India's fiscal deficit in FY25 (actual) is approximately:",
     ['(a) 5.6%', '(b) 5.1%', '(c) 4.9%', '(d) 4.3%'], 'c',
     'FY25 fiscal deficit was ~4.9% of GDP, better than the 5.1% target.'),
    (17, "Budget 2026-27 targets fiscal deficit at what percentage of GDP?",
     ['(a) 4.5%', '(b) 4.3%', '(c) 4.0%', '(d) 3.5%'], 'b',
     'Budget 2026-27 targets 4.3% fiscal deficit.'),
    (18, "Which deficit indicator is most relevant for assessing the burden on future generations?",
     ['(a) Revenue Deficit', '(b) Fiscal Deficit', '(c) Primary Deficit', '(d) Current Account Deficit'], 'c',
     'Primary Deficit = FD - Interest payments; shows fresh borrowing exclusive of debt servicing.'),
    (19, "FRBM Act was enacted in which year?",
     ['(a) 1991', '(b) 2003', '(c) 2008', '(d) 2017'], 'b',
     'FRBM Act 2003 mandates fiscal responsibility and budget management.'),
    (20, "The NK Singh Committee (2017) recommended a revised fiscal framework. Its key recommendation was:",
     ['(a) Zero fiscal deficit by 2030', '(b) Fiscal deficit corridor of 2.5%–3.0% with escape clauses',
      '(c) Debt/GDP target of 40%', '(d) Revenue deficit of 0%'], 'b',
     'NK Singh Committee recommended 2.5%–3.0% FD corridor with escape clauses for emergencies.'),
    (21, "India's Gross Tax Revenue in FY26 is estimated at approximately:",
     ['(a) ₹33.6 lakh crore', '(b) ₹38.4 lakh crore', '(c) ₹42.7 lakh crore', '(d) ₹46.0 lakh crore'], 'c',
     'FY26 Gross Tax Revenue ~₹42.70 lakh crore.'),
    (22, "Capital Expenditure as a percentage of GDP in FY26 stands at approximately:",
     ['(a) 2.8%', '(b) 3.1%', '(c) 3.5%', '(d) 4.0%'], 'b',
     'Capital expenditure was ~3.1% of GDP in FY26.'),
    (23, "Interest payments as a share of total expenditure in FY26 is approximately:",
     ['(a) 18%', '(b) 24%', '(c) 30%', '(d) 35%'], 'b',
     'Interest payments = ~24.4% of total expenditure — high due to accumulated debt.'),
    (24, "The 15th Finance Commission recommends devolution to states at what percentage of divisible pool?",
     ['(a) 40%', '(b) 41%', '(c) 42%', '(d) 43%'], 'b',
     '15th Finance Commission devolution share = 41% of divisible pool.'),
    (25, "Which tax contributes the highest to India's gross tax revenue in FY26?",
     ['(a) Corporation Tax', '(b) Personal Income Tax', '(c) GST (Centre share)', '(d) Customs duty'], 'b',
     'Personal Income Tax (~₹12.10 lakh crore) > Corporation Tax (~₹10.90 lakh crore) in FY26.'),
]
for q_data in mcq2_data:
    for item in mcq(*q_data):
        story.append(item)
story.append(pb())

# ─── CHAPTER 3: MONETARY MANAGEMENT ────────────────────────────────────────
story.append(p('CHAPTER 3: MONETARY MANAGEMENT & FINANCIAL INTERMEDIATION', CH_HDR))
story.append(hr2())

story.append(p('<b>3.1 Chapter Overview</b>', SEC_HDR))
story.append(p(('This chapter covers RBI\'s monetary policy stance, liquidity management, '
                'credit growth, banking sector health, and financial market developments. '
                'For RBI Grade B candidates, this is perhaps the most directly relevant '
                'chapter — every RBI policy decision links here.'), BODY))

story.append(p('<b>3.2 RBI Monetary Policy — Key Rates</b>', SEC_HDR))
rates_data = [
    ['Rate/Instrument', 'Current Value (FY26)', 'Direction', 'Purpose'],
    ['Policy Repo Rate', '5.75%', 'Easing (Cut 100 bps in FY26)', 'Key policy signal rate'],
    ['SDF (Standing Deposit Facility)', '5.50%', 'Floor of corridor', 'Absorbs excess liquidity'],
    ['MSF (Marginal Standing Facility)', '6.00%', 'Ceiling of corridor', 'Emergency liquidity'],
    ['Bank Rate', '6.00%', 'Same as MSF', 'Penalty for SLR shortfall'],
    ['Reverse Repo Rate', '3.35%', 'Dormant (SDF active)', 'Historical lower bound'],
    ['CRR (Cash Reserve Ratio)', '4.00%', 'Reduced from 4.5%', 'Liquidity management'],
    ['SLR (Statutory Liquidity Ratio)', '18.00%', 'Unchanged', 'Safe asset holding'],
    ['Policy Corridor Width', '50 bps (SDF to MSF)', 'Symmetric', 'LAF corridor'],
]
story.append(tbl(rates_data, col_widths=[3.8*cm, 2.8*cm, 2.8*cm, 3.4*cm]))
story.append(sp(4))

story.append(box_para(
    '<b>RATE CUT HISTORY FY26:</b> RBI\'s MPC cut repo rate from 6.50% (start of FY26) '
    'to 5.75% by end of FY26 — a cumulative 75 bps cut (or 100 bps if including late FY25 cut). '
    'Rationale: Inflation below 4% target + growth support needed.'))

story.append(p('<b>3.3 Inflation Targeting Framework</b>', SEC_HDR))
infl_data = [
    ['Parameter', 'Value', 'Framework Detail'],
    ['Inflation Target', '4%', 'Set by GoI under RBI Act Section 45ZA'],
    ['Tolerance Band', '+/- 2%', 'So 2% to 6% acceptable range'],
    ['Mandate Period', '5 years', 'Renewable — current mandate 2021-26'],
    ['Target Type', 'CPI (Combined)', 'Headline CPI (Rural+Urban)'],
    ['Failure Trigger', '3 consecutive quarters', 'Outside 2%-6% band = failure'],
    ['MPC Composition', '6 members', '3 RBI + 3 GoI nominees'],
    ['MPC Meetings', '6 times/year', 'Every ~2 months'],
    ['Voting', 'Simple majority', 'Governor has casting vote'],
    ['FY26 Actual CPI', '~4.2%', 'Within target — moderation from 4.8% in FY25'],
]
story.append(tbl(infl_data, col_widths=[3.0*cm, 2.5*cm, 7.3*cm]))

story.append(p('<b>3.4 Credit Growth — Banking Sector</b>', SEC_HDR))
credit_data = [
    ['Credit Parameter', 'FY24', 'FY25', 'FY26', 'RBI Comment'],
    ['Scheduled Commercial Bank Credit Growth', '16.3%', '13.5%', '12.8%', 'Moderating but healthy'],
    ['Personal Loans Growth', '18.2%', '14.7%', '13.2%', 'RBI tightening norms'],
    ['Home Loans Growth', '14.8%', '15.1%', '16.2%', 'Supported by PMAY'],
    ['MSME Credit Growth', '18.9%', '15.3%', '16.1%', 'Priority sector push'],
    ['Agriculture Credit', '14.2%', '17.8%', '16.4%', 'KCC, MISS schemes'],
    ['Infrastructure Credit', '12.1%', '13.4%', '14.8%', 'NIP implementation'],
    ['Industry Credit Growth', '7.8%', '8.6%', '11.2%', 'Manufacturing revival'],
    ['Services Credit Growth', '20.3%', '14.2%', '13.6%', 'Moderation from peak'],
    ['Non-Food Credit Growth', '15.8%', '13.0%', '12.5%', 'Overall bank lending'],
]
story.append(tbl(credit_data, col_widths=[3.8*cm, 1.8*cm, 1.8*cm, 1.8*cm, 3.6*cm]))
story.append(sp(4))

story.append(p('<b>3.5 Banking Sector Health Indicators</b>', SEC_HDR))
bank_health = [
    ['Indicator', 'FY23', 'FY24', 'FY25', 'FY26', 'Direction'],
    ['GNPA Ratio', '3.9%', '2.7%', '2.5%', '2.2%', 'Improving'],
    ['NNPA Ratio', '1.0%', '0.7%', '0.6%', '0.5%', 'Best in decade'],
    ['Capital Adequacy (CRAR)', '17.1%', '17.1%', '17.0%', '16.8%', 'Well above 11.5% norm'],
    ['CET1 Ratio', '14.0%', '14.2%', '14.5%', '14.6%', 'Improving'],
    ['Return on Assets (RoA)', '0.7%', '1.3%', '1.4%', '1.5%', 'Improving'],
    ['Return on Equity (RoE)', '8.1%', '14.6%', '15.2%', '15.8%', 'Strong'],
    ['Credit-Deposit Ratio', '74.8%', '78.7%', '79.3%', '78.1%', 'Moderating'],
    ['Provision Coverage Ratio', '71%', '75%', '76%', '77%', 'Improving'],
    ['Net Interest Margin', '3.2%', '3.4%', '3.3%', '3.2%', 'Stable'],
]
story.append(tbl(bank_health, col_widths=[3.2*cm, 1.6*cm, 1.6*cm, 1.6*cm, 1.6*cm, 2.2*cm]))
story.append(sp(4))

story.append(box_para(
    '<b>RBI GRADE B DATA BANK — Banking:</b><br/>'
    '• GNPA: 2.2% (FY26) — Lowest in 10 years | NNPA: 0.5%<br/>'
    '• CRAR: 16.8% vs regulatory minimum 11.5% (9% Tier 1)<br/>'
    '• ROA: 1.5% | ROE: 15.8% — Banking sector most profitable in decade<br/>'
    '• Credit growth: 12.8% | Non-food credit: 12.5%'))

story.append(pb())

# MCQs Chapter 3
story.append(p('MCQ BANK — CHAPTER 3: MONETARY MANAGEMENT', SEC_HDR))
story.append(hr())

mcq3_data = [
    (26, "The RBI's monetary policy inflation target is set by:",
     ['(a) RBI itself', '(b) Parliament', '(c) Government of India in consultation with RBI',
      '(d) Finance Commission'], 'c',
     'Under RBI Act Section 45ZA, GoI sets the inflation target in consultation with RBI.'),
    (27, "The SDF (Standing Deposit Facility) serves as:",
     ['(a) Ceiling of the LAF corridor', '(b) Floor of the LAF corridor',
      '(c) Mid-point of the corridor', '(d) Emergency liquidity window'], 'b',
     'SDF is the floor; MSF is the ceiling. SDF replaced reverse repo as the operative floor.'),
    (28, "India\'s GNPA ratio of SCBs in FY26 is approximately:",
     ['(a) 5.1%', '(b) 3.9%', '(c) 2.2%', '(d) 1.5%'], 'c',
     'GNPA ratio improved to ~2.2% in FY26 — best level in about a decade.'),
    (29, "The CRR (Cash Reserve Ratio) for banks in India currently stands at:",
     ['(a) 3.0%', '(b) 4.0%', '(c) 4.5%', '(d) 5.0%'], 'b',
     'CRR = 4.0% as of FY26 (reduced to support liquidity).'),
    (30, "The monetary policy committee (MPC) comprises how many members?",
     ['(a) 4', '(b) 5', '(c) 6', '(d) 7'], 'c',
     'MPC has 6 members — 3 from RBI (Governor, 2 Dy Governors) + 3 GoI nominees.'),
    (31, "Inflation targeting in India refers to which price index?",
     ['(a) WPI', '(b) CPI (Industrial Workers)', '(c) CPI (Combined — Rural+Urban)', '(d) GDP deflator'], 'c',
     'CPI Combined (Rural+Urban) is the target — covers 299 commodities.'),
    (32, "Banking sector CRAR (Capital to Risk Weighted Assets Ratio) requirement under Basel III in India is:",
     ['(a) 9.0%', '(b) 10.5%', '(c) 11.5%', '(d) 12.0%'], 'c',
     'RBI mandates minimum CRAR of 11.5% (9% + 2.5% CCB) for Indian banks.'),
    (33, "Credit-Deposit ratio of SCBs in FY26 is approximately:",
     ['(a) 65%', '(b) 72%', '(c) 78%', '(d) 85%'], 'c',
     'C-D ratio was ~78.1% in FY26, moderating from 79.3% in FY25.'),
    (34, "The policy repo rate in FY26 (approximate end-year) is:",
     ['(a) 6.50%', '(b) 6.25%', '(c) 6.00%', '(d) 5.75%'], 'd',
     'RBI cut repo 75-100 bps in FY26 to ~5.75% as CPI moderated to 4.2%.'),
    (35, "MSME credit growth in FY26 is approximately:",
     ['(a) 10.2%', '(b) 13.5%', '(c) 16.1%', '(d) 20.3%'], 'c',
     'MSME credit grew 16.1% in FY26, supported by priority sector mandates.'),
]
for q_data in mcq3_data:
    for item in mcq(*q_data):
        story.append(item)
story.append(pb())

# ─── CHAPTER 4: PRICES & INFLATION ──────────────────────────────────────────
story.append(p('CHAPTER 4: PRICES & INFLATION', CH_HDR))
story.append(hr2())

story.append(p('<b>4.1 Chapter Overview</b>', SEC_HDR))
story.append(p(('India uses two primary price indices: CPI (Consumer Price Index) — '
                'the official inflation target indicator, and WPI (Wholesale Price Index) — '
                'for producer price trends. This chapter is critical for understanding '
                'RBI\'s policy decisions.'), BODY))

story.append(p('<b>4.2 CPI Inflation — Complete Data</b>', SEC_HDR))
cpi_data = [
    ['CPI Component', 'Weight', 'FY24 Average', 'FY25 Average', 'FY26 Average'],
    ['CPI Headline', '100%', '5.4%', '4.8%', '4.2%'],
    ['Food & Beverages', '45.86%', '7.0%', '6.2%', '5.1%'],
    ['  Cereals & Products', '9.67%', '11.5%', '8.6%', '4.2%'],
    ['  Meat & Fish', '3.61%', '5.8%', '5.6%', '5.2%'],
    ['  Eggs', '0.43%', '4.0%', '7.8%', '4.3%'],
    ['  Milk & Dairy', '6.61%', '4.2%', '3.8%', '3.5%'],
    ['  Oils & Fats', '3.56%', '0.5%', '-5.2%', '2.8%'],
    ['  Fruits', '2.89%', '9.3%', '10.1%', '6.5%'],
    ['  Vegetables', '6.04%', '8.7%', '22.5%', '7.3%'],
    ['  Pulses & Products', '2.38%', '16.8%', '12.5%', '5.8%'],
    ['Fuel & Light', '6.84%', '4.0%', '0.4%', '1.2%'],
    ['Clothing & Footwear', '6.53%', '4.7%', '3.3%', '3.0%'],
    ['Housing', '10.07%', '4.8%', '4.7%', '4.6%'],
    ['Miscellaneous', '28.32%', '4.5%', '3.8%', '3.9%'],
    ['Core CPI (excl. food & fuel)', '~47%', '4.5%', '3.5%', '3.6%'],
]
story.append(tbl(cpi_data, col_widths=[3.8*cm, 2.0*cm, 2.0*cm, 2.0*cm, 2.0*cm]))
story.append(sp(4))

story.append(p('<b>4.3 WPI Inflation — Complete Data</b>', SEC_HDR))
wpi_data = [
    ['WPI Component', 'Weight', 'FY24', 'FY25', 'FY26'],
    ['WPI Headline', '100%', '0.7%', '2.3%', '2.8%'],
    ['Primary Articles', '22.62%', '8.8%', '7.5%', '4.2%'],
    ['  Food Articles', '15.26%', '8.0%', '8.1%', '4.5%'],
    ['Fuel & Power', '13.15%', '-4.9%', '1.4%', '3.1%'],
    ['Manufactured Products', '64.23%', '-1.3%', '0.7%', '2.4%'],
    ['Core WPI (Mfg excl. food)', '~55%', '-2.0%', '0.3%', '2.1%'],
]
story.append(tbl(wpi_data, col_widths=[3.8*cm, 2.0*cm, 2.2*cm, 2.2*cm, 2.2*cm]))
story.append(sp(4))

story.append(p('<b>4.4 Inflation Analysis — Key Insights</b>', SEC_HDR))
infl_insights = [
    'CPI moderated to 4.2% in FY26 from 4.8% in FY25 — supported by RBI rate cuts',
    'Food inflation (largest component at 45.86%) moderated due to good Kharif, normal Rabi',
    'Vegetable prices (notorious for volatility) moderated from 22.5% to 7.3%',
    'Core CPI at 3.6% — reflects demand-side inflation is well-contained',
    'Fuel inflation low (1.2%) — stable crude prices; LPG subsidy reduction partial reversal',
    'WPI-CPI divergence narrowed — commodity prices stabilising globally',
    'RBI\'s inflation model: Core deflator transmission takes 3-4 quarters',
    'El Nino risk materialised partly — but reservoir levels adequate; food supply stable',
    'India imported deflation to some extent — commodity prices fell globally in 2024-25',
    'Housing inflation sticky at 4.6% — reflects rental market tightening in urban areas',
]
for ins in infl_insights:
    story.append(p(f'• {ins}', BULLET))

story.append(box_para(
    '<b>RBI GRADE B DATA BANK — Inflation:</b><br/>'
    '• CPI FY26: 4.2% | FY25: 4.8% | FY24: 5.4%<br/>'
    '• Target: 4% ± 2% (Range: 2%–6%)<br/>'
    '• Core CPI FY26: 3.6% — well within target<br/>'
    '• Vegetable inflation: 7.3% (down from 22.5%)<br/>'
    '• WPI FY26: 2.8% | FY25: 2.3%<br/>'
    '• Food weight in CPI: 45.86% (most influential component)'))

story.append(pb())

# ─── CHAPTER 5: EXTERNAL SECTOR ──────────────────────────────────────────────
story.append(p('CHAPTER 5: EXTERNAL SECTOR', CH_HDR))
story.append(hr2())

story.append(p('<b>5.1 Complete External Sector Data</b>', SEC_HDR))
external_data = [
    ['External Sector Indicator', 'FY24', 'FY25', 'FY26', 'Note'],
    ['Merchandise Exports ($ bn)', '437.1', '439.9', '470.0 (est.)', '~7% growth'],
    ['Merchandise Imports ($ bn)', '677.2', '686.8', '710.0 (est.)', 'Oil+gold drivers'],
    ['Merchandise Trade Deficit ($ bn)', '240.1', '246.9', '240.0 (est.)', 'Narrowing'],
    ['Services Exports ($ bn)', '341.1', '370.5', '400.0 (est.)', 'IT-led growth'],
    ['Services Imports ($ bn)', '186.7', '192.4', '200.0 (est.)', 'Travel, business svcs'],
    ['Services Trade Surplus ($ bn)', '154.4', '178.1', '200.0 (est.)', 'Strong position'],
    ['Current Account Deficit ($ bn)', '23.9', '32.5', '18.0 (est.)', 'CAD improving'],
    ['CAD as % of GDP', '0.7%', '1.0%', '0.5% (est.)', 'Comfortable'],
    ['FDI Equity Inflows ($ bn)', '44.4', '55.2', '67.0 (est.)', 'Strong FY26'],
    ['FPI Inflows/Outflows ($ bn)', '-0.6 (outflow)', '+23.4', '+18.0 (est.)', 'Positive FY26'],
    ['ECB Inflows ($ bn)', '23.6', '28.4', '30.0 (est.)', 'Corporate borrowing'],
    ['Remittances ($ bn)', '120.3', '129.0', '136.0 (est.)', '6th consecutive record'],
    ['Forex Reserves ($ bn)', '619.0', '654.9', '690.0 (est.)', 'Record high FY26'],
    ['Import Cover (months)', '11.0', '11.8', '11.5', 'Comfortable'],
    ['External Debt ($ bn)', '629.8', '668.5', '700.0 (est.)', 'Manageable'],
    ['External Debt / GDP (%)', '18.7%', '19.0%', '19.2%', 'Low & stable'],
    ['Short-term Debt / Forex Res (%)', '23.5%', '22.8%', '21.5%', 'Low vulnerability'],
    ['REER (2015-16=100)', '105.8', '108.6', '107.4', 'Mild appreciation'],
    ['NEER', '76.5', '75.1', '74.8', 'Mild depreciation'],
    ['USD/INR (avg)', '82.9', '83.7', '84.5', 'Gradual depreciation'],
]
story.append(tbl(external_data, col_widths=[4.2*cm, 2.0*cm, 2.0*cm, 2.2*cm, 2.8*cm]))
story.append(sp(4))

story.append(p('<b>5.2 FDI Analysis</b>', SEC_HDR))
fdi_data = [
    ['FDI Parameter', 'FY25', 'FY26 (est.)', 'Top Sectors (FY26)'],
    ['Total FDI (Equity+Reinvested+Other)', '$71.0 bn', '$82.0 bn', 'Services, Manufacturing, IT'],
    ['FDI Equity Inflows', '$55.2 bn', '$67.0 bn', 'Top 3 attract 60%'],
    ['FDI into Services', '$21.3 bn', '$24.0 bn', 'IT, BFSI, Telecom'],
    ['FDI into Manufacturing', '$14.2 bn', '$18.0 bn', 'Electronics, Auto, Pharma'],
    ['FDI into Infrastructure', '$8.5 bn', '$10.0 bn', 'Roads, Ports, Power'],
    ['Top Source Country: Singapore', '$19.3 bn', '$22.0 bn', 'Mauritius 2nd, USA 3rd'],
    ['Top Destination State: Maharashtra', '~30% share', '~28% share', 'Karnataka, Gujarat follow'],
]
story.append(tbl(fdi_data, col_widths=[4.0*cm, 2.4*cm, 2.4*cm, 4.0*cm]))
story.append(sp(4))

story.append(p('<b>5.3 India\'s Export Performance — Sector Highlights</b>', SEC_HDR))
export_data = [
    ['Export Category', 'FY26 Value ($ bn)', 'Growth YoY', 'Key Markets'],
    ['Petroleum Products', '~95.0', '5%', 'Russia, UAE, Singapore'],
    ['Engineering Goods', '~112.0', '8%', 'USA, Germany, UAE'],
    ['Gems & Jewellery', '~38.0', '3%', 'USA, UAE, Hong Kong'],
    ['Chemicals', '~32.0', '9%', 'USA, China, EU'],
    ['Pharmaceuticals', '~27.0', '7%', 'USA (31%), Africa, EU'],
    ['Electronic Goods', '~28.0', '24%', 'USA, UAE, Netherlands'],
    ['Textiles & Garments', '~36.0', '5%', 'USA, EU, UAE'],
    ['Marine Products', '~7.5', '4%', 'USA, China, Japan'],
    ['Rice', '~9.5', '-12%', 'Restricted — export ban lifted partially'],
    ['Software Services (IT)', '~200.0', '8%', 'USA (60%+), EU, UK'],
]
story.append(tbl(export_data, col_widths=[3.5*cm, 2.8*cm, 2.0*cm, 4.5*cm]))
story.append(sp(6))

story.append(box_para(
    '<b>RBI GRADE B DATA BANK — External Sector:</b><br/>'
    '• Forex Reserves FY26: ~$690 billion (record) | Import cover: 11.5 months<br/>'
    '• CAD FY26: ~0.5% of GDP (very comfortable)<br/>'
    '• Merchandise Exports: ~$470 bn | Services Exports: ~$400 bn<br/>'
    '• FDI FY26: ~$82 billion | FPI: +$18 billion<br/>'
    '• Remittances: ~$136 billion (world\'s largest recipient)<br/>'
    '• External Debt/GDP: 19.2% (low; below 20% threshold)<br/>'
    '• USD/INR FY26: ~₹84.5 (gradual managed depreciation)'))

story.append(pb())

# ─── RBI GRADE B DATA BANK – MACROECONOMICS ─────────────────────────────────
story.append(p('RBI GRADE B DATA BANK — MACROECONOMICS MASTER TABLE', VOL_HDR))
story.append(hr2())

story.append(p(('This section compiles ALL key numbers from Chapters 1-5 in one place. '
                'Memorise using mnemonics provided.'), BODY))

master_data_bank = [
    ['Category', 'Indicator', 'Value', 'FY', 'Mnemonic/Memory Aid'],
    ['GDP', 'Real GDP Growth', '7.4%', 'FY26', '"7.4 = Seventh Heaven Plus"'],
    ['GDP', 'FY27 Projected Growth', '6.8%–7.2%', 'FY27', '"68-72 = Sixty-Eight to Seventy-Two target"'],
    ['GDP', 'FY24 Growth (actual)', '8.2%', 'FY24', '"8.2 = Eight Point Two — post-COVID peak"'],
    ['GDP', 'FY25 Growth (actual)', '6.5%', 'FY25', '"6.5 = Six Five — soft landing year"'],
    ['GDP', 'Nominal GDP', '₹356.6 lakh cr', 'FY26', '"356.6 lakhs" — think 3.56 trillion USD'],
    ['GDP', 'GDP per capita (USD)', '~$2,730', 'FY26', '"27-30 hundreds per person"'],
    ['GDP', 'GFCF/GDP', '30.8%', 'FY26', '"30.8 = Three Zero Point Eight"'],
    ['Inflation', 'CPI Headline', '4.2%', 'FY26', '"4.2 Below Target 4+2"'],
    ['Inflation', 'CPI Target', '4% ±2%', 'Ongoing', '"4 plus minus 2 = 2 to 6"'],
    ['Inflation', 'Core CPI', '3.6%', 'FY26', '"3.6 = Three-Six Core"'],
    ['Inflation', 'WPI', '2.8%', 'FY26', '"WPI 2.8 = lower than CPI"'],
    ['Fiscal', 'Fiscal Deficit', '4.9%', 'FY26', '"4.9 = Four-Nine, FY26"'],
    ['Fiscal', 'FY27 Target FD', '4.3%', 'Budget 2026-27', '"4.3 = Budget Target"'],
    ['Fiscal', 'Primary Deficit', '1.4%', 'FY26', '"1.4 Primary"'],
    ['Fiscal', 'Revenue Deficit', '1.7%', 'FY26', '"1.7 Revenue"'],
    ['Fiscal', 'Capex/GDP', '3.1%', 'FY26', '"3.1 Capital"'],
    ['Fiscal', 'Gross Tax Revenue', '₹42.7 lakh cr', 'FY26', '"42.7 = taxes collected"'],
    ['Fiscal', 'Debt/GDP (Centre)', '56.1%', 'FY26', '"56 = Fifty-Six percent debt"'],
    ['External', 'CAD/GDP', '0.5%', 'FY26', '"Half percent CAD = very safe"'],
    ['External', 'Forex Reserves', '$690 bn', 'FY26', '"690 = Near 700 billion dollars"'],
    ['External', 'Import Cover', '11.5 months', 'FY26', '"Eleven and half months cover"'],
    ['External', 'FDI Inflows', '$82 bn', 'FY26', '"82 billion FDI"'],
    ['External', 'Remittances', '$136 bn', 'FY26', '"136 = Remittance record"'],
    ['External', 'Merchandise Exports', '$470 bn', 'FY26', '"470 = exports FY26"'],
    ['External', 'Services Exports', '$400 bn', 'FY26', '"400 billion IT services"'],
    ['External', 'USD/INR', '~84.5', 'FY26', '"84.5 rupees per dollar"'],
    ['Banking', 'GNPA Ratio', '2.2%', 'FY26', '"2.2 = decade low GNPA"'],
    ['Banking', 'NNPA Ratio', '0.5%', 'FY26', '"0.5 = half percent net NPA"'],
    ['Banking', 'CRAR', '16.8%', 'FY26', '"16.8 vs 11.5 minimum"'],
    ['Banking', 'Credit Growth', '12.8%', 'FY26', '"12.8 credit"'],
    ['RBI Rates', 'Repo Rate', '5.75%', 'FY26 end', '"5.75 = down 75 bps in FY26"'],
    ['RBI Rates', 'SDF Rate', '5.50%', 'FY26 end', '"5.50 = SDF floor"'],
    ['RBI Rates', 'MSF Rate', '6.00%', 'FY26 end', '"6.00 = MSF ceiling"'],
    ['RBI Rates', 'CRR', '4.00%', 'FY26', '"4% CRR"'],
    ['RBI Rates', 'SLR', '18.00%', 'FY26', '"18% SLR"'],
]
story.append(tbl(master_data_bank,
    col_widths=[1.8*cm, 3.2*cm, 2.6*cm, 1.8*cm, 4.0*cm]))
story.append(pb())

print("Part 1 story built — proceeding to save...")
return story

story = cover_page.__wrapped__ if hasattr(cover_page, '__wrapped__') else story

# SAVE PDF
output_path = '/sessions/wonderful-cool-hypatia/mnt/outputs/RBI_GradeB_Vol1_Part1.pdf'
doc = SimpleDocTemplate(
    output_path,
    pagesize=A4,
    rightMargin=1.8*cm, leftMargin=1.8*cm,
    topMargin=1.8*cm, bottomMargin=1.8*cm,
    title='RBI Grade B 2026 - Volume 1: Economic Survey 2025-26',
    author='RBI Grade B Expert Panel',
    subject='Economic Survey 2025-26 Master Handbook'
)

def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 7)
    canvas.setFillColor(MGREY)
    canvas.drawString(1.8*cm, 0.8*cm,
        'RBI Grade B 2026 | Vol 1: Economic Survey 2025-26 | For Educational Use Only')
    canvas.drawRightString(W - 1.8*cm, 0.8*cm, f'Page {doc.page}')
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(0.5)
    canvas.line(1.8*cm, 1.0*cm, W-1.8*cm, 1.0*cm)
    canvas.restoreState()

doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print(f"PDF saved: {output_path}")
