#!/usr/bin/env python3
"""
Quantitative Stylometric Voice Fingerprint Extractor for `academic-writing-twin`.
Computes mathematical writing-voice metrics from user-approved sample documents
(.md, .txt, .docx, or text .pdf) WITHOUT storing or dumping raw sample passages.
"""

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    import fitz
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False


CN_CONNECTORS = [
    "在此基础上", "首先", "其次", "最后", "此外", "进一步", "由此可见",
    "相比之下", "综合来看", "然而", "不过", "因此", "与此同时", "具体而言",
    "一方面", "另一方面", "综上所述", "值得注意的是", "总而言之",
]

SELF_REF_TERMS = ["本文", "本研究", "我们", "笔者", "作者"]


def load_paragraphs(path: Path) -> List[str]:
    ext = path.suffix.lower()
    if ext in (".md", ".txt"):
        raw = path.read_text(encoding="utf-8")
        if raw.startswith("---"):
            parts = raw.split("---", 2)
            if len(parts) == 3:
                raw = parts[2]
        paras = []
        in_code = False
        for line in raw.splitlines():
            st = line.strip()
            if st.startswith("```"):
                in_code = not in_code
                continue
            if in_code or not st or st.startswith(("#", "|", "![", "$$", ">")):
                continue
            paras.append(st)
        return paras
    if ext == ".docx":
        if not HAS_DOCX:
            raise RuntimeError("python-docx is required for .docx input")
        doc = Document(str(path))
        return [p.text.strip() for p in doc.paragraphs if p.text.strip() and "Heading" not in (p.style.name if p.style else "")]
    if ext == ".pdf":
        if not HAS_FITZ:
            raise RuntimeError("PyMuPDF (fitz) is required for .pdf input")
        doc = fitz.open(str(path))
        paras = []
        for page in doc:
            for block in page.get_text("blocks"):
                txt = re.sub(r"\s+", " ", block[4]).strip()
                if len(txt) >= 20:
                    paras.append(txt)
        return paras
    raise SystemExit(f"Unsupported input format: {ext}")


def mean_std(vals: List[float]) -> Dict[str, float]:
    if not vals:
        return {"mean": 0.0, "std": 0.0, "median": 0.0}
    m = sum(vals) / len(vals)
    var = sum((v - m) ** 2 for v in vals) / max(len(vals) - 1, 1)
    sv = sorted(vals)
    mid = len(sv) // 2
    med = sv[mid] if len(sv) % 2 else (sv[mid - 1] + sv[mid]) / 2.0
    return {"mean": round(m, 1), "std": round(math.sqrt(var), 1), "median": round(med, 1)}


def analyze_voice(paths: List[Path]) -> Dict[str, Any]:
    all_paras = []
    for p in paths:
        all_paras.extend(load_paragraphs(p))

    body_paras = [
        p for p in all_paras
        if len(re.findall(r"[\u4e00-\u9fff]", p)) >= 30 or len(re.findall(r"\b[A-Za-z]{2,}\b", p)) >= 18
    ]
    full_text = "\n".join(body_paras)
    cn_chars = len(re.findall(r"[\u4e00-\u9fff]", full_text))
    en_words = len(re.findall(r"\b[A-Za-z]{2,}\b", full_text))

    if cn_chars < 50 and en_words < 50:
        return {
            "files": [p.name for p in paths],
            "extractable_cn_chars": cn_chars,
            "extractable_en_words": en_words,
            "warning": "Insufficient extractable prose (file may be a scanned PDF or mostly tables). Confirm voice via Grill-Me interview instead.",
        }

    is_zh = cn_chars >= en_words
    para_lens = [len(re.findall(r"[\u4e00-\u9fff]", p)) if is_zh else len(re.findall(r"\b[A-Za-z0-9\-']+\b", p)) for p in body_paras]
    sents = [s.strip() for s in re.split(r"[。！？.!?]+", full_text) if len(re.findall(r"[\u4e00-\u9fffA-Za-z]", s)) >= 8]
    sent_lens = [len(re.findall(r"[\u4e00-\u9fff]", s)) for s in sents] if is_zh else [len(s.split()) for s in sents]
    sents_per_para = [max(1, len(re.findall(r"[。！？]" if is_zh else r"[.!?](?:\s|$|\^?\[)", p))) for p in body_paras]

    scale = max(cn_chars / 1000.0, 0.1) if cn_chars >= en_words else max(en_words / 1000.0, 0.1)
    parens = len(re.findall(r"[（(][^（）()]{1,60}[）)]", full_text))
    cn_en_parens = len(re.findall(r"[\u4e00-\u9fff]{1,8}[（(][A-Za-z][A-Za-z0-9\s\-/_]{1,35}[）)]", full_text))
    em_dashes = len(re.findall(r"——|--|—", full_text))
    quotes = len(re.findall(r"“[^”]{1,80}”|\"[^\"]{1,80}\"", full_text))

    conn_counts = Counter({c: full_text.count(c) for c in CN_CONNECTORS if full_text.count(c) > 0})
    self_ref_counts = Counter({t: full_text.count(t) for t in SELF_REF_TERMS if full_text.count(t) > 0})

    return {
        "files_analyzed": [p.name for p in paths],
        "dominant_language": "zh" if cn_chars >= en_words else "en",
        "body_paragraphs_analyzed": len(body_paras),
        "total_cn_chars": cn_chars,
        "total_en_words": en_words,
        "paragraph_length_stats": mean_std(para_lens),
        "sentences_per_paragraph": mean_std(sents_per_para),
        "sentence_length_stats_burstiness": mean_std(sent_lens),
        "punctuation_per_1k": {
            "parentheses": round(parens / scale, 2),
            "cn_en_parenthetical_glosses_total": cn_en_parens,
            "em_dashes_total": em_dashes,
            "quote_pairs": round(quotes / scale, 2),
        },
        "top_authentic_connectors": conn_counts.most_common(8),
        "self_reference_preference": self_ref_counts.most_common(5),
        "note": "Present these distilled metrics to the user and ask for explicit approval before saving to style_dna.md.",
    }


def main():
    parser = argparse.ArgumentParser(description="Compute quantitative voice fingerprint from user writing samples.")
    parser.add_argument("--input", type=Path, nargs="+", required=True, help="One or more sample files (.md/.txt/.docx/.pdf)")
    parser.add_argument("--out-json", type=Path, help="Optional JSON output path")
    args = parser.parse_args()

    stats = analyze_voice(args.input)
    out = json.dumps(stats, ensure_ascii=False, indent=2)
    print(out)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(out, encoding="utf-8")


if __name__ == "__main__":
    main()
