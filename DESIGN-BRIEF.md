# Unified ToolHub — Design Brief

A single hand-off doc for designing the UI. **The dark concept is fixed** — design dark-first. Everything below reflects what's built today; a designer can restyle within these constraints or propose changes, but should keep the structure and dark identity.

---

## 1. What it is

An internal web "tool hub" — one launcher that hosts many small tools as components. Two kinds:
- **Instant tools** — run fully client-side in the browser (no backend).
- **Job tools** — submit a task to a backend, watch a live log, download output.

No login, no accounts. It's a fast, private, developer-flavored utility platform. **13 tools today**, designed to grow.

---

## 2. Screens to design

**A. Home / launcher** (single scrolling page)
1. Sticky top header (glass) — logo + wordmark, nav (Tools · Why · How it works), a search field that opens a command palette, mobile hamburger.
2. Hero — small pill label, large 2-line headline (2nd line is a gradient), sub-paragraph, two buttons (primary + ghost), a row of 4 stat tiles, ambient background (blurred color orbs + faint grid), a scroll cue.
3. Tools — section heading + filter chips (All / Instant / Jobs, each with a count) + a responsive grid of tool cards.
4. Why ToolHub — 3 equal feature cards (icon + title + one line).
5. How it works — 3 numbered steps.
6. Footer — one muted line.

**B. Tool page** (when a tool is open)
- Breadcrumb row ("← All tools / <Tool name>").
- Tool header banner — gradient icon tile + tool name + kind tag + one-line tagline, with a gradient accent edge.
- Tool body — varies per tool (text areas, forms, result panels, image grids, a QR canvas, etc.).

**C. Command palette** (opens with Ctrl/⌘ K or the search field)
- Centered modal over a dimmed blur. Search input at top, scrollable list of tools (icon tile + name + tagline + kind tag), keyboard-hint footer.

**D. Toasts** — small notifications, bottom-right, auto-dismiss (success / error / info).

---

## 3. Design tokens (current — keep or evolve, stay dark)

Colors
- Page background: `#08080b`  · secondary bg `#0d0d12`
- Surfaces (cards/panels): `#131319`, `#1a1a22`, `#202029`
- Borders (hairline): `rgba(255,255,255,0.08)`; stronger `rgba(255,255,255,0.15)`
- Text: primary `#ECECF1` · muted `#9797a6` · faint `#64646f`
- Accent: `#7c6cff` (indigo-violet), hover `#8f80ff`, secondary accent `#22d3ee` (cyan)
- Signature gradient: `linear-gradient(100deg, #7c6cff, #a855f7, #22d3ee)` — used on the headline word, primary buttons, icon tiles, active chips/tabs
- Status: success `#34d399` · error `#fb7185` · warning `#fbbf24`

Type
- UI font: **Inter** (weights 400/500/600/700/800)
- Code/mono: **JetBrains Mono**
- Headline is big and tight (~58px desktop, weight 800, negative letter-spacing). Body 14–18px.

Shape & depth
- Radii: 8px (small), 12px (controls/cards), 18px (large cards/panels)
- Soft shadows only; flat surfaces; subtle 1px borders. No heavy skeuomorphism.

Icons
- **react-icons → Lucide set** (line icons, monochrome). Each tool has one line icon on a gradient tile. Please spec icons from Lucide so they map 1:1.

Motion (already implemented — designer can keep in mind)
- Scroll-reveal fade-up on sections, parallax hero orbs, count-up stats, gradient shimmer on the headline, hover lifts on cards, a top scroll-progress bar.

---

## 4. Component inventory (states to cover)

- **Header** — default; scrolled (glass/blur); mobile (hamburger).
- **Search field / pill** — rest, hover, focus; shows "Search tools" + shortcut badge (Ctrl K / ⌘K).
- **Command palette** — empty, with results, active/hover row, no-match.
- **Tool card** — icon tile, name, tagline, 3–4 capability bullets (check marks), a kind tag (Instant = green, Job = violet), a "Open tool →" link; hover state (lift + glow).
- **Filter chips** — default and active (active = gradient fill), with count badge.
- **Buttons** — primary (gradient), ghost (outline), secondary, danger, small.
- **Stat tile** — number (gradient text) + label.
- **Feature card** (Why section) — gradient icon tile + title + text.
- **Step card** — numbered badge + title + text.
- **Tool header banner** — gradient icon + title + kind tag + tagline + accent edge.
- **Form controls** — text input, textarea (mono), select, range slider, checkbox; focus ring in accent.
- **Result / panel** — bordered container, key-value rows, code block (mono), copy affordance.
- **Job panel** — status chip (queued/running/succeeded/failed), live log (mono, scrollable), output file list.
- **Toast** — success / error / info.

---

## 5. The 13 tools (name · kind)

Instant: JSON Formatter, JWT Decoder, Encoder & Hash, Diff Viewer, Regex Tester, UUID Generator, Timestamp Converter, Color Studio, QR Code Generator, CSS Minifier, WebP Converter.
Jobs: HTML Validation Checker, PDF Generator.

(Cards are uniform — you only need to design the card template once; the icon + text differ per tool.)

---

## 6. Constraints & guidance

- **Dark theme is mandatory.** Don't design a light variant unless asked.
- Keep the **two-tone gradient accent** as the identity (or propose a replacement gradient — but keep a single signature gradient, not many random colors).
- Layout is content-width ~1120–1180px, centered, generous whitespace.
- **Responsive:** design at least **desktop 1440px** and **mobile 390px**. Breakpoints in use: 860 / 720 / 420px. On mobile the nav collapses to the hamburger and grids go single-column.
- Accessibility: readable contrast on the dark bg, visible focus states, works with reduced-motion.

---

## 7. How to hand it back to me

Whatever's easiest — I implement from any of these:
1. **A screenshot / PNG export** pasted into chat (fastest; I rebuild by eye).
2. **Image files** dropped into the project folder.
3. **A connected Figma or Canva** — then I can read frames + tokens directly (needs you to connect it in claude.ai connector settings first).

Most useful to include: the **Home page** and **one Tool page** as frames, plus any **token changes** (colors/fonts/radii) if you want them different from section 3. I'll map your design onto the existing component architecture and flag anything that can't translate cleanly.
