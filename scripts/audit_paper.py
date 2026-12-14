#!/usr/bin/env python3
"""
Rule-Driven Anti-AI & Academic Specification Auditor for `academic-writing-twin`.
Supports Markdown (--md), Word (.docx), and LaTeX (--tex), and dynamically merges
Layer 1 Core rules + Layer 2 Persona overrides while enforcing `[LOCKED]` Core hard redlines!
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

try:
    from docx import Document
    from docx.oxml.ns import qn
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


CN_AI_CLICHES = [
    r"综上所述",
    r"总而言之",
    r"值得注意的是",
    r"不可否认的是",
    r"显而易见",
    r"犹如一把双刃剑",
    r"是一把双刃剑",
    r"在当今.{0,12}背景下",
    r"具有重要.{0,8}现实意义.{0,6}深远影响",
    r"赋能",
    r"抓手",
    r"闭环生态",
]

EN_AI_CLICHES = [
    r"\bdelve(?:s|d|ing)?\b",
    r"\btapestry\b",
    r"\bit(?:'s| is) worth noting\b",
    r"\bin today(?:'s|s) fast-paced world\b",
    r"\btestament to\b",
    r"\bnot just .{1,30}, but (?:also )?",
]

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U00002600-\U000027BF"
    "\U0001FA00-\U0001FAFF"
    "]+"
)

DEFAULT_RULES: Dict[str, Any] = {
    "A1_NO_HEADING_UNDERLINES": True,
    "A2_THREE_LINE_TABLES": True,
    "A3_MAX_YU_HEADING_RATIO": 0.20,
    "B1_NO_CN_EN_PARENS": True,
    "B2_STRICT_EM_DASH_QUOTES": True,
    "B3_ANTI_CLICHE": True,
    "C1_COMPLETE_PARAGRAPHS": True,
    "C2_NO_BULLET_PROSE": True,
    "D1_SUPERSCRIPT_CITATIONS_1TO1": True,
    "D2_UNIFORM_REFS_NO_DOI_URL": True,
    "D4_NO_AI_DISCLOSURE_SECTION": False,
}


SKILL_ROOT = Path(__file__).resolve().parents[1]
RULE_LINE_RE = re.compile(
    r"^\s*-\s*`([A-Z]\d+_[A-Z0-9_]+)`:\s*\*\*([^*]+)\*\*(?:\s*(\[LOCKED\]))?"
)


def _parse_rule_value(raw_val: str) -> Any:
    up = raw_val.strip().upper()
    if up in ("ON", "TRUE", "YES"):
        return True
    if up in ("OFF", "FALSE", "NO", "WAIVED", "SKIP"):
        return False
    try:
        return float(raw_val.strip())
    except ValueError:
        return raw_val.strip()


def _parse_rules_file(path: Path) -> Dict[str, Tuple[Any, bool, str]]:
    parsed: Dict[str, Tuple[Any, bool, str]] = {}
    if not path or not path.exists():
        return parsed
    for line in path.read_text(encoding="utf-8").splitlines():
        m = RULE_LINE_RE.match(line)
        if not m:
            continue
        key, raw_val, locked = m.group(1), m.group(2).strip(), bool(m.group(3))
        parsed[key] = (_parse_rule_value(raw_val), locked, raw_val)
    return parsed


def load_layered_rules(
    core_rules_path: Path = None,
    persona_rules_path: Path = None,
    single_rules_path: Path = None,
    persona_id: str = None,
) -> Tuple[Dict[str, Any], List[str], List[str]]:
    """
    Merge Layer 1 Core rules + Layer 2 Persona overrides (or a single --rules file).
    Returns: (effective_rules_dict, source_descriptions, lock_violation_errors)
    """
    cfg = dict(DEFAULT_RULES)
    sources: List[str] = []
    lock_errors: List[str] = []

    if persona_id and not core_rules_path and not persona_rules_path:
        core_rules_path = SKILL_ROOT / "references" / "memory" / "core" / "active_rules.md"
        persona_rules_path = SKILL_ROOT / "references" / "memory" / "personas" / persona_id / "rules_override.md"
        if not persona_rules_path.parent.exists():
            lock_errors.append(f"Persona '{persona_id}' not found at {persona_rules_path.parent}")

    if single_rules_path and not core_rules_path:
        core_rules_path = single_rules_path

    core_parsed: Dict[str, Tuple[Any, bool, str]] = {}
    if core_rules_path and core_rules_path.exists():
        sources.append(f"Layer 1 Core: {core_rules_path}")
        core_parsed = _parse_rules_file(core_rules_path)
        for key, (val, _locked, _raw) in core_parsed.items():
            cfg[key] = val

    if persona_rules_path and persona_rules_path.exists():
        sources.append(f"Layer 2 Persona: {persona_rules_path}")
        p_parsed = _parse_rules_file(persona_rules_path)
        for key, (val, _locked, raw_val) in p_parsed.items():
            if key in core_parsed and core_parsed[key][1]:
                core_val, _, core_raw = core_parsed[key]
                if val != core_val:
                    lock_errors.append(
                        f"Persona '{persona_id or persona_rules_path.parent.name}' attempted to override "
                        f"[LOCKED] Core rule {key} (Core={core_raw} [LOCKED] vs Persona={raw_val}). "
                        f"Keeping Core [LOCKED] rule enforced."
                    )
                continue
            cfg[key] = val

    return cfg, sources, lock_errors


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2]
    return text


def count_chinese(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def is_caption_line(line: str) -> bool:
    st = line.strip()
    if not re.match(r"^(表\s*\d+\.\d+|图\s*\d+\.\d+|附图\s*\d+)\s+\S+", st):
        return False
    if st.endswith(("。", "！", "？", "；", "：")):
        return False
    return len(st) <= 50


def parse_md_sections(md_text: str) -> Tuple[List[Dict], str, str, str]:
    text = strip_frontmatter(md_text)
    lines = text.splitlines()

    headings = []
    in_code = False
    section_mode = "front"
    body_lines, ref_lines, appendix_lines = [], [], []

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            if section_mode == "body":
                body_lines.append(line)
            elif section_mode == "appendix":
                appendix_lines.append(line)
            continue
        if in_code:
            if section_mode == "body":
                body_lines.append(line)
            elif section_mode == "appendix":
                appendix_lines.append(line)
            continue

        m = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            low = title.lower()
            if title in ("摘要", "目录") or low in ("abstract", "table of contents", "contents"):
                section_mode = "front"
            elif title.startswith("参考文献") or low in ("references", "bibliography"):
                section_mode = "refs"
            elif title.startswith("附录") or low.startswith("appendix"):
                section_mode = "appendix"
            elif level == 1 and re.match(r"^(第[一二三四五六七八九十]+章|\d+\.?\s+)", title):
                section_mode = "body"
            elif section_mode == "front" and level == 1:
                section_mode = "body"

            headings.append({"line": idx, "level": level, "title": title, "zone": section_mode})

        if section_mode == "body":
            body_lines.append(line)
        elif section_mode == "refs":
            ref_lines.append(line)
        elif section_mode == "appendix":
            appendix_lines.append(line)

    return headings, "\n".join(body_lines), "\n".join(ref_lines), "\n".join(appendix_lines)


def audit_markdown(md_path: Path, rules: Dict[str, Any]) -> List[Dict]:
    results = []
    raw_text = md_path.read_text(encoding="utf-8")
    text_no_fm = strip_frontmatter(raw_text)
    headings, body_text, ref_text, _ = parse_md_sections(raw_text)

    def clean_prose_lines(s: str) -> List[Tuple[int, str]]:
        out = []
        in_code = False
        in_math = False
        for i, line in enumerate(s.splitlines(), 1):
            st = line.strip()
            if st.startswith("```"):
                in_code = not in_code
                continue
            if st.startswith("$$"):
                if not (st.endswith("$$") and len(st) > 4):
                    in_math = not in_math
                continue
            if in_code or in_math or not st:
                continue
            if st.startswith("#") or st.startswith("|") or st.startswith("!["):
                continue
            if is_caption_line(st) or re.match(r"^\[!|^>", st):
                continue
            out.append((i, st))
        return out

    body_paras = clean_prose_lines(body_text)
    body_prose_all = "\n".join(p for _, p in body_paras)
    cn_chars = count_chinese(body_prose_all)
    en_words = len(re.findall(r"\b[A-Za-z]{2,}\b", body_prose_all))
    is_english_doc = en_words > cn_chars
    size_unit = max(en_words if is_english_doc else cn_chars, 1)

    if rules.get("A1_NO_HEADING_UNDERLINES", True):
        hr_lines = []
        in_code = False
        for idx, line in enumerate(text_no_fm.splitlines(), 1):
            st = line.strip()
            if st.startswith("```"):
                in_code = not in_code
                continue
            if not in_code and re.match(r"^([-*_])\1{2,}$", st):
                hr_lines.append(idx)
        results.append({
            "rule": "A1_MD_NO_HR_LINES",
            "status": "PASS" if not hr_lines else "FAIL",
            "detail": f"Horizontal divider lines found at lines: {hr_lines}" if hr_lines else "Zero horizontal divider lines in Markdown.",
        })

    if rules.get("A2_THREE_LINE_TABLES", True):
        emojis = EMOJI_RE.findall(text_no_fm)
        results.append({
            "rule": "A2_NO_EMOJIS",
            "status": "PASS" if not emojis else "FAIL",
            "detail": f"Found emojis: {emojis[:5]}" if emojis else "Zero emojis detected.",
        })

    yu_limit = rules.get("A3_MAX_YU_HEADING_RATIO", 0.20)
    if yu_limit is not False:
        yu_limit = float(yu_limit)
        body_headings = [h for h in headings if h["zone"] == "body"]
        yu_headings = [h["title"] for h in body_headings if ("与" in h["title"] or "及" in h["title"])]
        ratio = len(yu_headings) / max(len(body_headings), 1)
        results.append({
            "rule": "A3_HEADING_YU_RATIO",
            "status": "PASS" if ratio <= yu_limit else "FAIL",
            "detail": f"{len(yu_headings)}/{len(body_headings)} ({ratio:.1%}) body headings contain '与'/'及' (limit <= {yu_limit:.0%}): {yu_headings}",
        })

    if rules.get("B1_NO_CN_EN_PARENS", True):
        cn_en_hits = re.findall(r"[\u4e00-\u9fff]{1,8}[（(][A-Za-z][A-Za-z0-9\s\-/_]{1,35}[）)]", body_prose_all)
        results.append({
            "rule": "B1_NO_CN_EN_PARENS",
            "status": "PASS" if not cn_en_hits else "FAIL",
            "detail": f"Found {len(cn_en_hits)} '中文（English）' parenthetical glosses: {cn_en_hits[:10]}" if cn_en_hits else "Zero '中文（English）' parenthetical glosses.",
        })
        paren_pairs = len(re.findall(r"[（(][^（）()]{1,60}[）)]", body_prose_all))
        paren_density = paren_pairs / (size_unit / 1000.0)
        results.append({
            "rule": "B1_PAREN_DENSITY",
            "status": "PASS" if paren_density <= 6.0 else "WARN",
            "detail": f"{paren_pairs} parentheticals across {size_unit} {'EN words' if is_english_doc else 'CN chars'} ({paren_density:.2f}/1000, limit <= 6.0).",
        })

    if rules.get("B2_STRICT_EM_DASH_QUOTES", True):
        em_dashes = len(re.findall(r"——|--|—", body_prose_all))
        results.append({
            "rule": "B2_EM_DASH_COUNT",
            "status": "PASS" if em_dashes <= 1 else "FAIL",
            "detail": f"Found {em_dashes} em-dashes in body prose (limit <= 1).",
        })
        quote_pairs = len(re.findall(r"“[^”]{1,80}”|\"[^\"]{1,80}\"", body_prose_all))
        quote_density = quote_pairs / (size_unit / 1000.0)
        results.append({
            "rule": "B2_QUOTE_DENSITY",
            "status": "PASS" if quote_density <= 8.0 else "WARN",
            "detail": f"{quote_pairs} quote pairs across {size_unit} {'EN words' if is_english_doc else 'CN chars'} ({quote_density:.2f}/1000, limit <= 8.0).",
        })

    if rules.get("B3_ANTI_CLICHE", True):
        cliche_hits = []
        for pat in CN_AI_CLICHES:
            cliche_hits.extend(re.findall(pat, body_prose_all))
        for pat in EN_AI_CLICHES:
            cliche_hits.extend(re.findall(pat, body_prose_all, flags=re.I))
        bujin_count = len(re.findall(r"不仅.{1,30}而且", body_prose_all))
        if bujin_count > 2:
            cliche_hits.append(f"不仅...而且 x{bujin_count}")
        results.append({
            "rule": "B3_ANTI_CLICHE",
            "status": "PASS" if not cliche_hits else "FAIL",
            "detail": f"AI clichés detected: {cliche_hits[:10]}" if cliche_hits else "Zero banned AI clichés detected.",
        })

    if rules.get("C1_COMPLETE_PARAGRAPHS", True):
        short_paras = []
        para_lengths = []
        for line_no, p in body_paras:
            if re.match(r"^[-*+]\s+", p) or re.match(r"^\d+\.\s+", p):
                continue
            if p.endswith(("：", ":")):
                continue
            if is_english_doc:
                plen = len(re.findall(r"\b[A-Za-z0-9\-']+\b", p))
                sent_endings = len(re.findall(r"[.!?](?:\^?\[\d+[^\]]*\]\^?)?(?:\s|$)", p))
                min_len = 28
            else:
                plen = count_chinese(p)
                sent_endings = len(re.findall(r"[。！？]", p))
                min_len = 75
            para_lengths.append(plen)
            if plen < min_len or sent_endings <= 1:
                short_paras.append((line_no, plen, sent_endings, p[:40] + "..."))
        avg_len = sum(para_lengths) / max(len(para_lengths), 1)
        unit_lbl = "EN words" if is_english_doc else "CN chars"
        results.append({
            "rule": "C1_PARAGRAPH_COMPLETENESS",
            "status": "PASS" if len(short_paras) <= 1 else "FAIL",
            "detail": f"Avg body paragraph length={avg_len:.0f} {unit_lbl}; {len(short_paras)} short/single-sentence body paragraphs (limit <= 1): {short_paras[:5]}",
        })

    if rules.get("C2_NO_BULLET_PROSE", True):
        bullet_lines = []
        for line_no, p in body_paras:
            if re.match(r"^[-*+]\s+", p) or re.match(r"^\*\*[^*]{2,20}\*\*[：:]", p):
                bullet_lines.append((line_no, p[:40]))
        results.append({
            "rule": "C2_NO_BULLET_PROSE",
            "status": "PASS" if not bullet_lines else "FAIL",
            "detail": f"Found {len(bullet_lines)} bullet/bold-lead outline lines in body: {bullet_lines[:6]}" if bullet_lines else "Zero bullet-list/outline fragments in body prose.",
        })

    if rules.get("D1_SUPERSCRIPT_CITATIONS_1TO1", True):
        cite_raw = re.findall(r"\^?\[(\d+(?:[,，\-–]\d+)*)\]\^?(?!\()", body_text)
        cited_order = []
        for group in cite_raw:
            for part in re.split(r"[,，]", group):
                if "-" in part or "–" in part:
                    a, b = re.split(r"[-–]", part)
                    for n in range(int(a), int(b) + 1):
                        cited_order.append(n)
                else:
                    cited_order.append(int(part))
        first_appearance = []
        for n in cited_order:
            if n not in first_appearance:
                first_appearance.append(n)
        ref_nums = [int(m) for m in re.findall(r"(?m)^\[(\d+)\]\s+", ref_text)]
        expected_seq = list(range(1, len(ref_nums) + 1))

        cite_issues = []
        if not ref_nums:
            cite_issues.append("No numbered references [n] found in References section.")
        if sorted(set(cited_order)) != sorted(ref_nums):
            cite_issues.append(
                f"Mismatch! Cited-not-in-refs={sorted(set(cited_order) - set(ref_nums))}, Uncited-refs={sorted(set(ref_nums) - set(cited_order))}"
            )
        if first_appearance != expected_seq:
            cite_issues.append(f"First appearance order {first_appearance} != sequential {expected_seq}")
        results.append({
            "rule": "D1_CITATIONS_1TO1_ORDER",
            "status": "PASS" if not cite_issues else "FAIL",
            "detail": "; ".join(cite_issues) if cite_issues else f"All {len(ref_nums)} citations match 1-to-1 in exact first-appearance order.",
        })

    if rules.get("D2_UNIFORM_REFS_NO_DOI_URL", True):
        doi_url_hits = re.findall(r"(?i)(doi\s*:|https?://|访问日期|10\.\d{4,9}/)", ref_text)
        results.append({
            "rule": "D2_REFS_UNIFORM_NO_DOI_URL",
            "status": "PASS" if not doi_url_hits else "FAIL",
            "detail": f"Found DOI/URL/access-date artifacts in References: {doi_url_hits[:8]}" if doi_url_hits else "References are uniform with zero DOIs/URLs.",
        })

    if rules.get("D4_NO_AI_DISCLOSURE_SECTION", False):
        ai_sec = [h["title"] for h in headings if re.search(r"人工智能.*说明|AI.*使用说明|AI.*声明", h["title"], re.I)]
        results.append({
            "rule": "D4_NO_AI_DISCLOSURE_SECTION",
            "status": "PASS" if not ai_sec else "FAIL",
            "detail": f"Prohibited AI-disclosure heading found: {ai_sec}" if ai_sec else "Zero unrequested AI-disclosure sections.",
        })

    tables_def, figs_def = [], []
    for line in body_text.splitlines():
        if is_caption_line(line):
            mt = re.match(r"^表\s*(\d+\.\d+)\s+", line.strip())
            mf = re.match(r"^图\s*(\d+\.\d+)\s+", line.strip())
            if mt:
                tables_def.append(mt.group(1))
            elif mf:
                figs_def.append(mf.group(1))
    unreferenced = []
    for t in tables_def:
        if len(re.findall(rf"表\s*{re.escape(t)}(?!\d)", body_text)) < 2:
            unreferenced.append(f"表{t}")
    for f in figs_def:
        if len(re.findall(rf"图\s*{re.escape(f)}(?!\d)", body_text)) < 2:
            unreferenced.append(f"图{f}")
    results.append({
        "rule": "D3_TABLES_FIGS_REFERENCED",
        "status": "PASS" if not unreferenced else "FAIL",
        "detail": f"Unreferenced captions: {unreferenced}" if unreferenced else f"All {len(tables_def)} tables and {len(figs_def)} figures are referenced in prose.",
    })

    return results


def audit_docx(docx_path: Path, rules: Dict[str, Any]) -> List[Dict]:
    if not HAS_DOCX:
        return [{"rule": "DOCX_AVAILABLE", "status": "WARN", "detail": "python-docx not installed."}]
    doc = Document(str(docx_path))
    results = []

    if rules.get("A1_NO_HEADING_UNDERLINES", True):
        heading_borders = []
        for p in doc.paragraphs:
            st_name = p.style.name if p.style else ""
            if "Heading" in st_name or re.match(r"^(第[一二三四五六七八九十]+章|\d+\.\d+)", p.text.strip()):
                pPr = p._p.find(qn("w:pPr"))
                if pPr is not None:
                    pBdr = pPr.find(qn("w:pBdr"))
                    if pBdr is not None and pBdr.find(qn("w:bottom")) is not None:
                        b_val = pBdr.find(qn("w:bottom")).get(qn("w:val"), "")
                        if b_val not in ("none", "nil", ""):
                            heading_borders.append(p.text.strip()[:30])
        results.append({
            "rule": "A1_DOCX_NO_HEADING_BORDERS",
            "status": "PASS" if not heading_borders else "FAIL",
            "detail": f"Heading bottom borders found on: {heading_borders}" if heading_borders else "Zero heading bottom borders in DOCX XML.",
        })

    if rules.get("A2_THREE_LINE_TABLES", True):
        bad_tables = []
        for idx, tbl in enumerate(doc.tables, 1):
            tblPr = tbl._tbl.tblPr
            tblBorders = tblPr.find(qn("w:tblBorders")) if tblPr is not None else None
            if tblBorders is not None:
                for side in ("left", "right", "insideV"):
                    el = tblBorders.find(qn(f"w:{side}"))
                    if el is not None and el.get(qn("w:val")) not in ("none", "nil", None):
                        bad_tables.append(f"Table {idx} has {side} border={el.get(qn('w:val'))}")
            shaded = False
            for row in tbl.rows:
                for cell in row.cells:
                    tcPr = cell._tc.find(qn("w:tcPr"))
                    if tcPr is not None:
                        shd = tcPr.find(qn("w:shd"))
                        if shd is not None and shd.get(qn("w:fill"), "auto").upper() not in ("AUTO", "FFFFFF", ""):
                            shaded = True
            if shaded:
                bad_tables.append(f"Table {idx} has shaded cells")
        results.append({
            "rule": "A2_DOCX_THREE_LINE_TABLES",
            "status": "PASS" if not bad_tables else "FAIL",
            "detail": "; ".join(bad_tables) if bad_tables else f"All {len(doc.tables)} tables conform to clean three-line academic style (zero vertical rules, zero shading).",
        })

    raw_leaks = []
    leak_re = re.compile(r"(\$\$|\$[A-Za-z\\]|\\mathrm|\\frac|\\sum|\\sqrt|\\lambda|\\hat|\\bar|\bfrac\{|\bsqrt\{|\bbegin\{|\bend\{|\*\*\S|\^\[\d+\]\^|^#{1,3}\s)")
    for p in doc.paragraphs:
        txt = p.text.strip()
        if txt:
            m = leak_re.search(txt)
            if m:
                raw_leaks.append(f"{m.group(0)} in '{txt[:35]}...'")
    results.append({
        "rule": "A5_DOCX_NO_RAW_SYNTAX",
        "status": "PASS" if not raw_leaks else "FAIL",
        "detail": f"Raw Markdown/LaTeX leaked into DOCX: {raw_leaks[:8]}" if raw_leaks else "Zero raw Markdown/LaTeX tokens leaked into DOCX.",
    })

    if rules.get("D1_SUPERSCRIPT_CITATIONS_1TO1", True):
        non_sup_cites = []
        in_refs = False
        for p in doc.paragraphs:
            txt = p.text.strip()
            if txt == "参考文献" or txt.lower() in ("references", "bibliography"):
                in_refs = True
                continue
            if txt.startswith("附录") or txt.lower().startswith("appendix"):
                in_refs = False
                continue
            if in_refs:
                continue
            for r in p.runs:
                if re.search(r"\[\d+(?:[,，\-–]\d+)*\]", r.text) and not r.font.superscript:
                    non_sup_cites.append(r.text.strip())
        results.append({
            "rule": "D1_DOCX_SUPERSCRIPT_CITATIONS",
            "status": "PASS" if not non_sup_cites else "FAIL",
            "detail": f"Non-superscript in-text citations found: {non_sup_cites[:10]}" if non_sup_cites else "All in-text [n] citations in DOCX are properly superscripted.",
        })

    return results


def audit_latex(tex_path: Path, rules: Dict[str, Any]) -> List[Dict]:
    tex = tex_path.read_text(encoding="utf-8")
    results = []

    sec_titles = re.findall(r"\\(?:section|subsection|subsubsection)\*?\{([^}]+)\}", tex)
    yu_limit = rules.get("A3_MAX_YU_HEADING_RATIO", 0.20)
    if yu_limit is not False and sec_titles:
        yu_hits = [t for t in sec_titles if ("与" in t or "及" in t)]
        ratio = len(yu_hits) / len(sec_titles)
        results.append({
            "rule": "A3_TEX_HEADING_YU_RATIO",
            "status": "PASS" if ratio <= float(yu_limit) else "FAIL",
            "detail": f"{len(yu_hits)}/{len(sec_titles)} ({ratio:.1%}) LaTeX headings contain '与'/'及' (limit <= {float(yu_limit):.0%}).",
        })

    if rules.get("A2_THREE_LINE_TABLES", True):
        has_vlines = bool(re.search(r"\\begin\{tabular\}\{[^}]*\|", tex))
        results.append({
            "rule": "A2_TEX_THREE_LINE_TABLES",
            "status": "PASS" if not has_vlines else "FAIL",
            "detail": "Vertical rules '|' found in LaTeX tabular spec." if has_vlines else "Zero vertical borders in LaTeX tabular environments.",
        })

    if rules.get("B1_NO_CN_EN_PARENS", True):
        hits = re.findall(r"[\u4e00-\u9fff]{1,8}[（(][A-Za-z][A-Za-z0-9\s\-/_]{1,35}[）)]", tex)
        results.append({
            "rule": "B1_TEX_NO_CN_EN_PARENS",
            "status": "PASS" if not hits else "FAIL",
            "detail": f"Found {len(hits)} '中文（English）' glosses in LaTeX: {hits[:8]}" if hits else "Zero '中文（English）' glosses in LaTeX.",
        })

    if rules.get("D2_UNIFORM_REFS_NO_DOI_URL", True):
        bib_m = re.search(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", tex, re.S)
        bib_txt = bib_m.group(0) if bib_m else ""
        doi_hits = re.findall(r"(?i)(doi\s*:|https?://|10\.\d{4,9}/)", bib_txt)
        results.append({
            "rule": "D2_TEX_REFS_UNIFORM",
            "status": "PASS" if not doi_hits else "FAIL",
            "detail": f"DOI/URL found in LaTeX bibliography: {doi_hits[:6]}" if doi_hits else "LaTeX bibliography is uniform with zero DOIs/URLs.",
        })

    return results


def main():
    parser = argparse.ArgumentParser(description="Rule-driven academic paper auditor (MD / DOCX / LaTeX).")
    parser.add_argument("--md", type=Path, help="Path to Markdown source")
    parser.add_argument("--docx", type=Path, help="Path to generated .docx file")
    parser.add_argument("--tex", type=Path, help="Path to generated .tex file")
    parser.add_argument("--persona", type=str, help="Layer 2 Persona ID (auto-merges Layer 1 Core + Persona overrides & enforces [LOCKED] redlines)")
    parser.add_argument("--core-rules", type=Path, help="Explicit Layer 1 Core active_rules.md path")
    parser.add_argument("--persona-rules", type=Path, help="Explicit Layer 2 Persona rules_override.md path")
    parser.add_argument("--rules", type=Path, help="Single active_rules.md path (backward-compatible standalone mode)")
    parser.add_argument("--json-out", type=Path, help="Optional JSON report output path")
    args = parser.parse_args()

    if not any([args.md, args.docx, args.tex]):
        parser.error("Provide at least one of --md, --docx, or --tex")

    rules, rule_sources, lock_errors = load_layered_rules(
        core_rules_path=args.core_rules,
        persona_rules_path=args.persona_rules,
        single_rules_path=args.rules,
        persona_id=args.persona,
    )
    all_results = []
    for err in lock_errors:
        all_results.append({"rule": "LOCKED_CORE_REDLINE_CONFLICT", "status": "FAIL", "detail": err})
    if args.md:
        all_results.extend(audit_markdown(args.md, rules))
    if args.docx:
        all_results.extend(audit_docx(args.docx, rules))
    if args.tex:
        all_results.extend(audit_latex(args.tex, rules))

    fails = [r for r in all_results if r["status"] == "FAIL"]
    warns = [r for r in all_results if r["status"] == "WARN"]

    print("=== ACADEMIC WRITING TWIN AUDIT REPORT ===")
    for src in rule_sources:
        print(f"Rules loaded from: {src}")
    for r in all_results:
        print(f"[{r['status']:4s}] {r['rule']}: {r['detail']}")
    print(f"SUMMARY: {len(all_results) - len(fails) - len(warns)} PASS, {len(warns)} WARN, {len(fails)} FAIL")

    if args.json_out:
        args.json_out.write_text(json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8")

    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
