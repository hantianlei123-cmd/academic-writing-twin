#!/usr/bin/env python3
"""
Format & Typography Extractor for `academic-writing-twin`.
Extracts fonts, font sizes, line spacing, indents, margins, heading styles,
and page-number alignment from a reference `.docx` or `.pdf` file into JSON.
Gracefully detects scanned (image-only) PDFs instead of emitting bogus defaults.
"""

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict

try:
    from docx import Document
    from docx.oxml.ns import qn
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    import fitz
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False


def extract_from_docx(docx_path: Path) -> Dict[str, Any]:
    if not HAS_DOCX:
        raise RuntimeError("python-docx is required to extract from .docx")
    doc = Document(str(docx_path))

    cn_fonts = Counter()
    en_fonts = Counter()
    body_sizes = Counter()
    line_spacings = Counter()
    indents = Counter()
    heading_specs = {}

    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        st_name = p.style.name if p.style else "Normal"
        pf = p.paragraph_format

        if "Heading" in st_name:
            for r in p.runs:
                if r.text.strip():
                    rPr = r._r.find(qn("w:rPr"))
                    ea = None
                    if rPr is not None and rPr.find(qn("w:rFonts")) is not None:
                        ea = rPr.find(qn("w:rFonts")).get(qn("w:eastAsia"))
                    sz = round(r.font.size.pt, 1) if r.font.size else None
                    heading_specs.setdefault(
                        st_name,
                        {"cn_font": ea or r.font.name, "size_pt": sz, "bold": bool(r.font.bold), "align": str(p.alignment)},
                    )
                    break
            continue

        if len(txt) >= 30:
            if pf.line_spacing:
                ls = round(pf.line_spacing.pt, 1) if hasattr(pf.line_spacing, "pt") else round(float(pf.line_spacing), 2)
                line_spacings[ls] += 1
            if pf.first_line_indent and hasattr(pf.first_line_indent, "pt"):
                indents[round(pf.first_line_indent.pt, 1)] += 1
            for r in p.runs:
                if not r.text.strip():
                    continue
                if r.font.size:
                    body_sizes[round(r.font.size.pt, 1)] += 1
                if r.font.name:
                    en_fonts[r.font.name] += 1
                rPr = r._r.find(qn("w:rPr"))
                if rPr is not None:
                    rf = rPr.find(qn("w:rFonts"))
                    if rf is not None and rf.get(qn("w:eastAsia")):
                        cn_fonts[rf.get(qn("w:eastAsia"))] += 1

    sec = doc.sections[0]
    margins = {
        "top_cm": round(sec.top_margin.cm, 2) if sec.top_margin else 2.54,
        "bottom_cm": round(sec.bottom_margin.cm, 2) if sec.bottom_margin else 2.54,
        "left_cm": round(sec.left_margin.cm, 2) if sec.left_margin else 2.8,
        "right_cm": round(sec.right_margin.cm, 2) if sec.right_margin else 2.8,
    }

    footer_align = "center"
    for s in doc.sections:
        for fp in s.footer.paragraphs:
            if fp.text.strip() or "PAGE" in fp._p.xml:
                al = str(fp.alignment or "").lower()
                if "right" in al:
                    footer_align = "right"
                elif "left" in al:
                    footer_align = "left"
                else:
                    footer_align = "center"

    return {
        "source_file": docx_path.name,
        "source_type": "docx",
        "cn_font": cn_fonts.most_common(1)[0][0] if cn_fonts else "宋体",
        "en_font": en_fonts.most_common(1)[0][0] if en_fonts else "Times New Roman",
        "body_size_pt": body_sizes.most_common(1)[0][0] if body_sizes else 12.0,
        "line_spacing": line_spacings.most_common(1)[0][0] if line_spacings else 1.5,
        "first_line_indent_pt": indents.most_common(1)[0][0] if indents else 24.0,
        "page_num_align": footer_align,
        "margins": margins,
        "headings": heading_specs,
        "font_distribution_top5": {"cn": cn_fonts.most_common(5), "en": en_fonts.most_common(5)},
    }


def extract_from_pdf(pdf_path: Path) -> Dict[str, Any]:
    if not HAS_FITZ:
        raise RuntimeError("PyMuPDF (fitz) is required to extract from .pdf")
    doc = fitz.open(str(pdf_path))
    fonts = Counter()
    sizes = Counter()
    total_chars = 0
    for page in doc:
        blocks = page.get_text("dict").get("blocks", [])
        for b in blocks:
            for line in b.get("lines", []):
                for sp in line.get("spans", []):
                    t = sp.get("text", "").strip()
                    if t:
                        total_chars += len(t)
                        fonts[sp.get("font", "")] += len(t)
                        sizes[round(sp.get("size", 12.0), 1)] += len(t)

    is_scanned = total_chars < 50
    result: Dict[str, Any] = {
        "source_file": pdf_path.name,
        "source_type": "pdf",
        "page_count": len(doc),
        "extracted_text_chars": total_chars,
        "is_scanned_pdf": is_scanned,
        "dominant_fonts_top5": fonts.most_common(5),
        "dominant_sizes_top5": sizes.most_common(5),
    }
    if is_scanned:
        result["note"] = (
            "Scanned or image-only PDF detected (<50 extractable text chars). "
            "Do NOT guess typography silently; visually inspect rendered pages and confirm font/spacing with the user."
        )
    else:
        result["note"] = "Map dominant PDF font names to local system fonts and confirm with user before saving."
    return result


def main():
    parser = argparse.ArgumentParser(description="Extract typography & layout specs from a reference .docx or .pdf.")
    parser.add_argument("--input", type=Path, required=True, help="Path to reference .docx or .pdf")
    parser.add_argument("--out-json", type=Path, help="Optional path to save extracted JSON config")
    args = parser.parse_args()

    if not args.input.exists():
        raise SystemExit(f"File not found: {args.input}")

    ext = args.input.suffix.lower()
    if ext == ".docx":
        spec = extract_from_docx(args.input)
    elif ext == ".pdf":
        spec = extract_from_pdf(args.input)
    else:
        raise SystemExit(f"Unsupported extension: {ext}. Provide .docx or .pdf.")

    text = json.dumps(spec, ensure_ascii=False, indent=2)
    print(text)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
