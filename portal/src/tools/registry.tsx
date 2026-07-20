import { ToolDef } from "./types";
import { LuBraces, LuKeyRound, LuHash, LuGitCompare, LuRegex, LuFingerprint, LuClock, LuPalette, LuQrCode, LuFileCode2, LuImage, LuFileCheck2, LuFileText } from "react-icons/lu";
import { JsonFormatter } from "./JsonFormatter";
import { JwtDecoder } from "./JwtDecoder";
import { EncoderHash } from "./EncoderHash";
import { DiffViewer } from "./DiffViewer";
import { RegexTester } from "./RegexTester";
import { UuidGenerator } from "./UuidGenerator";
import { TimestampConverter } from "./TimestampConverter";
import { ColorStudio } from "./ColorStudio";
import { QrGenerator } from "./QrGenerator";
import { CssMinifier } from "./CssMinifier";
import { WebpConverter } from "./WebpConverter";
import { HtmlValidationView } from "./HtmlValidationView";
import { PdfGeneratorView } from "./PdfGeneratorView";

export const REGISTRY: ToolDef[] = [
  { id: "json-formatter", name: "JSON Formatter", icon: LuBraces, kind: "instant", category: "Formatter",
    tagline: "Format, minify, validate and sort JSON — instantly.",
    capabilities: ["Pretty-print & minify", "Validation with errors", "Sort keys, copy, download"], component: JsonFormatter },
  { id: "jwt-decoder", name: "JWT Decoder", icon: LuKeyRound, kind: "instant", category: "Security",
    tagline: "Decode a JWT's header and payload, locally and privately.",
    capabilities: ["Header + payload", "Human-readable exp/iat", "Never leaves your browser"], component: JwtDecoder },
  { id: "encoder-hash", name: "Encoder & Hash", icon: LuHash, kind: "instant", category: "Security",
    tagline: "Base64, URL encoding and SHA hashing in one place.",
    capabilities: ["Base64 encode / decode", "URL encode / decode", "SHA-1/256/384/512"], component: EncoderHash },
  { id: "diff-viewer", name: "Diff Viewer", icon: LuGitCompare, kind: "instant", category: "Text",
    tagline: "Compare two blocks of text and see what changed.",
    capabilities: ["Line-by-line diff", "Added / removed counts", "Works on any text"], component: DiffViewer },
  { id: "regex-tester", name: "Regex Tester", icon: LuRegex, kind: "instant", category: "Dev-ops",
    tagline: "Test regular expressions with live match highlighting.",
    capabilities: ["Live highlighting", "Capture groups", "Flags support"], component: RegexTester },
  { id: "uuid-generator", name: "UUID Generator", icon: LuFingerprint, kind: "instant", category: "Dev-ops",
    tagline: "Generate UUID v4 identifiers in bulk.",
    capabilities: ["Bulk generation", "Copy one or all", "Cryptographically random"], component: UuidGenerator },
  { id: "timestamp-converter", name: "Timestamp Converter", icon: LuClock, kind: "instant", category: "Dev-ops",
    tagline: "Convert between Unix time and human-readable dates.",
    capabilities: ["Unix ↔ date", "UTC / local / ISO", "One-click now"], component: TimestampConverter },
  { id: "color-studio", name: "Color Studio", icon: LuPalette, kind: "instant", category: "Design",
    tagline: "Convert colors and check WCAG contrast ratios.",
    capabilities: ["HEX / RGB / HSL", "Contrast + AA/AAA", "Live preview"], component: ColorStudio },
  { id: "qr-generator", name: "QR Code Generator", icon: LuQrCode, kind: "instant", category: "Media",
    tagline: "Turn any text or URL into a downloadable QR code.",
    capabilities: ["Any text or URL", "Adjustable size", "Download PNG"], component: QrGenerator },
  { id: "css-minifier", name: "CSS Minifier", icon: LuFileCode2, kind: "instant", category: "Web",
    tagline: "Minify CSS in the browser. Fully client-side.",
    capabilities: ["Minify CSS instantly", "Live byte-savings", "100% in-browser"], component: CssMinifier },
  { id: "webp-converter", name: "WebP Converter", icon: LuImage, kind: "instant", category: "Media",
    tagline: "Convert images to/from WebP. Runs entirely in your browser.",
    capabilities: ["Images → WebP", "Quality control + batch", "Private, no upload"], component: WebpConverter },
  { id: "html-validation-checker", name: "HTML Validation Checker", icon: LuFileCheck2, kind: "job", category: "Web",
    tagline: "W3C-validate URLs, crawl sites, find broken links, audit compliance.",
    capabilities: ["W3C-validate URLs in Excel", "Crawl + validate a site", "Broken-link finder", "Compliance audit"], component: HtmlValidationView },
  { id: "pdf-generator", name: "PDF Generator", icon: LuFileText, kind: "job", category: "Docs",
    tagline: "Generate RBI Grade B handbook PDFs. (Execution needs an AI key.)",
    capabilities: ["6 handbook volumes", "AI-generated content", "Needs an AI key"], component: PdfGeneratorView, soon: true },
];

export const getTool = (id: string) => REGISTRY.find((t) => t.id === id);
