#!/usr/bin/env python3
r"""
Academic Word (.docx) & PDF Builder for `academic-writing-twin`.
Features:
- Fully style-config driven (`--style-json`): applies `cn_font`, `heading_font`, `en_font`,
  `body_size_pt`, `line_spacing`, `first_line_indent_pt`, `heading_bold`, `page_num_align`,
  `header_rule`, `chapter_page_break`, `fig_width_cm`, and margins.
- Smart caption detection + balanced-brace LaTeX-to-Unicode/Word-script math renderer.
- Strict academic three-line tables (zero vertical rules, zero shading).
- Genuine Word TOC field + `--pdf-only` Word COM TOC refresh & PDF export.
"""

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


DEFAULT_STYLE: Dict[str, Any] = {
    "cn_font": "宋体",
    "heading_font": "黑体",
    "en_font": "Times New Roman",
    "body_size_pt": 12.0,
    "h1_size_pt": 16.0,
    "h2_size_pt": 14.0,
    "h3_size_pt": 12.0,
    "h1_bold": True,
    "h2_bold": True,
    "h3_bold": True,
    "line_spacing": 1.5,
    "para_space_after_pt": 5.0,
    "first_line_indent_pt": 24.0,
    "table_font_cn": "宋体",
    "caption_font_cn": "宋体",
    "ref_font_cn": "宋体",
    "ref_size_pt": 10.5,
    "page_num_align": "center",
    "header_rule": False,
    "chapter_page_break": True,
    "fig_width_cm": 14.2,
    "appendix_fig_width_cm": 14.8,
    "margins": {"top_cm": 2.54, "bottom_cm": 2.54, "left_cm": 2.8, "right_cm": 2.8},
}


def set_run_font(run, cn_font="宋体", en_font="Times New Roman", size_pt=12.0, bold=False, italic=False, color=RGBColor(0, 0, 0)):
    run.font.name = en_font
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), en_font)
    rFonts.set(qn("w:hAnsi"), en_font)
    rFonts.set(qn("w:cs"), en_font)
    rFonts.set(qn("w:eastAsia"), cn_font)


def clear_paragraph_borders(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    existing = pPr.find(qn("w:pBdr"))
    if existing is not None:
        pPr.remove(existing)


def is_true_table_caption(lines: List[str], idx: int) -> bool:
    st = lines[idx].strip()
    if not re.match(r"^表\s*\d+\.\d+\s+\S+", st):
        return False
    if st.endswith(("。", "！", "？", "；", "：")) or len(st) > 50:
        return False
    j = idx + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    return j < len(lines) and lines[j].strip().startswith("|")


def is_true_figure_caption(line: str) -> bool:
    st = line.strip()
    if not re.match(r"^(图\s*\d+\.\d+|附图\s*\d+)\s+\S+", st):
        return False
    if st.endswith(("。", "！", "？", "；", "：")) or len(st) > 50:
        return False
    return True


def replace_balanced_cmd(s: str, cmd: str, fmt_fn) -> str:
    token = "\\" + cmd + "{"
    while token in s:
        start = s.index(token)
        i = start + len(token)
        depth = 1
        while i < len(s) and depth > 0:
            if s[i] == "{":
                depth += 1
            elif s[i] == "}":
                depth -= 1
            i += 1
        inner = s[start + len(token): i - 1]
        s = s[:start] + fmt_fn(inner) + s[i:]
    return s


def latex_to_clean_math(expr: str) -> str:
    s = expr.strip()
    if r"\begin{cases}" in s:
        s = re.sub(
            r"\\begin\{cases\}(.*?)\\end\{cases\}",
            lambda m: "{ " + " ;  ".join(p.strip().replace("&", " ") for p in m.group(1).split(r"\\") if p.strip()) + " }",
            s,
            flags=re.S,
        )
    inner_replacements = [
        (r"\\mathrm\{([^}]+)\}", r"\1"),
        (r"\\text\{([^}]+)\}", r"\1"),
        (r"\\hat\{y\}", "ŷ"),
        (r"\\bar\{x\}", "x̄"),
        (r"\\frac\{1\}\{N\}", "(1/N)"),
        (r"\\frac\{([^}]+)\}\{([^}]+)\}", r"(\1)/(\2)"),
        (r"\\sum_\{i=1\}\^\{N\}", "∑(i=1..N) "),
        (r"\\sum", "∑"),
        (r"\\left\|", "|"),
        (r"\\right\|", "|"),
        (r"\\left\(", "("),
        (r"\\right\)", ")"),
        (r"\\lambda", "λ"),
        (r"\\sigma", "σ"),
        (r"\\mu", "μ"),
        (r"\\times", "×"),
        (r"\\neq", "≠"),
        (r"\\leq", "≤"),
        (r"\\geq", "≥"),
        (r"\\approx", "≈"),
        (r"\\pm", "±"),
        (r"\\ln", "ln"),
        (r"\\quad", "    "),
        (r"\\,", " "),
    ]
    for pat, rep in inner_replacements:
        s = re.sub(pat, rep, s)
    s = replace_balanced_cmd(s, "sqrt", lambda inner: f"√[{inner}]" if "(" in inner else f"√({inner})")
    s = s.replace("\\", "")
    return s


def add_math_runs(p, raw_math: str, cn_font="宋体", size_pt=12.0):
    s = latex_to_clean_math(raw_math)
    tok_re = re.compile(r"(\^\{[^}]+\}|\^[A-Za-z0-9λ]+|_\{[^}]+\}|_[A-Za-z0-9]+)")
    pos = 0
    for m in tok_re.finditer(s):
        if m.start() > pos:
            seg = s[pos:m.start()]
            r = p.add_run(seg)
            is_func = bool(re.match(r"^(MAE|RMSE|Bias|IQR|ln|√|\s|[0-9+\-=(),.|/×≠≤≥∑\[\]])+$", seg))
            set_run_font(r, cn_font=cn_font, en_font="Cambria Math", size_pt=size_pt, italic=not is_func)
        tok = m.group(0)
        is_sup = tok.startswith("^")
        inner = tok[1:].strip("{}")
        r = p.add_run(inner)
        set_run_font(r, cn_font=cn_font, en_font="Cambria Math", size_pt=size_pt, italic=inner.isalpha())
        if is_sup:
            r.font.superscript = True
        else:
            r.font.subscript = True
        pos = m.end()
    if pos < len(s):
        seg = s[pos:]
        r = p.add_run(seg)
        is_func = bool(re.match(r"^(MAE|RMSE|Bias|IQR|ln|√|\s|[0-9+\-=(),.|/×≠≤≥∑\[\]])+$", seg))
        set_run_font(r, cn_font=cn_font, en_font="Cambria Math", size_pt=size_pt, italic=not is_func)


def add_page_number_field(paragraph, style: Dict[str, Any]):
    run = paragraph.add_run()
    set_run_font(run, cn_font=style["cn_font"], en_font=style["en_font"], size_pt=10.0)
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_toc_field(doc: Document, style: Dict[str, Any]):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("目  录")
    set_run_font(r, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=style["h1_size_pt"], bold=style["h1_bold"])

    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.line_spacing = style.get("toc_line_spacing", 1.45)
    run = p_toc.add_run()
    set_run_font(run, cn_font=style["cn_font"], en_font=style["en_font"], size_pt=11)
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "（右键更新域或使用 Word 导出自动刷新页码）"
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(placeholder)
    run._r.append(fldChar3)


def parse_frontmatter(md_text: str) -> Tuple[Dict[str, str], str]:
    meta: Dict[str, str] = {}
    if md_text.startswith("---"):
        parts = md_text.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"').strip("'")
            return meta, parts[2].lstrip("\n")
    return meta, md_text


def add_formatted_runs(p, text: str, cn_font="宋体", en_font="Times New Roman", size_pt=12.0, allow_cite_sup=True):
    token_re = re.compile(
        r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\$[^$\n]+\$|\^\[\d+(?:[,，\-–]\d+)*\]\^|\[\d+(?:[,，\-–]\d+)*\])"
    )
    pos = 0
    for m in token_re.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt)
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            r = p.add_run(tok[2:-2])
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, bold=True)
        elif tok.startswith("*") and tok.endswith("*"):
            r = p.add_run(tok[1:-1])
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, italic=True)
        elif tok.startswith("`") and tok.endswith("`"):
            r = p.add_run(tok[1:-1])
            set_run_font(r, cn_font=cn_font, en_font="Consolas", size_pt=max(size_pt - 1, 9.5))
        elif tok.startswith("$") and tok.endswith("$"):
            add_math_runs(p, tok[1:-1], cn_font=cn_font, size_pt=size_pt)
        elif allow_cite_sup and (tok.startswith("^[") or tok.startswith("[")):
            clean_cite = tok.strip("^")
            r = p.add_run(clean_cite)
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt)
            r.font.superscript = True
        else:
            r = p.add_run(tok)
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt)
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt)


def style_three_line_table(table):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = table._tbl.tblPr

    old_borders = tblPr.find(qn("w:tblBorders"))
    if old_borders is not None:
        tblPr.remove(old_borders)
    borders_xml = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '  <w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders_xml)

    tblW = tblPr.find(qn("w:tblW"))
    if tblW is not None:
        tblPr.remove(tblW)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="5000" w:type="pct"/>'))

    old_mar = tblPr.find(qn("w:tblCellMar"))
    if old_mar is not None:
        tblPr.remove(old_mar)
    tblPr.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        '  <w:top w:w="50" w:type="dxa"/>'
        '  <w:bottom w:w="50" w:type="dxa"/>'
        '  <w:left w:w="75" w:type="dxa"/>'
        '  <w:right w:w="75" w:type="dxa"/>'
        "</w:tblCellMar>"
    ))

    num_rows = len(table.rows)
    for r_idx, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0:
            trPr.append(OxmlElement("w:tblHeader"))

        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            tcPr = cell._tc.get_or_add_tcPr()
            old_shd = tcPr.find(qn("w:shd"))
            if old_shd is not None:
                tcPr.remove(old_shd)
            old_cb = tcPr.find(qn("w:tcBorders"))
            if old_cb is not None:
                tcPr.remove(old_cb)
            if r_idx == 0:
                tcPr.append(parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    '  <w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
                    '  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                    '  <w:left w:val="none"/>'
                    '  <w:right w:val="none"/>'
                    "</w:tcBorders>"
                ))
            elif r_idx == num_rows - 1:
                tcPr.append(parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    '  <w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
                    '  <w:left w:val="none"/>'
                    '  <w:right w:val="none"/>'
                    "</w:tcBorders>"
                ))


def add_cover_page(doc: Document, meta: Dict[str, str], style: Dict[str, Any]):
    for _ in range(3):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(10)

    if meta.get("institution"):
        p_inst = doc.add_paragraph()
        p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_inst.paragraph_format.space_after = Pt(18)
        r = p_inst.add_run(meta["institution"])
        set_run_font(r, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=18, bold=True)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(36)
    r = p_sub.add_run(meta.get("subtitle", "课程期末研究报告"))
    set_run_font(r, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=16, bold=False)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.4
    p_title.paragraph_format.space_after = Pt(64)
    r = p_title.add_run(meta.get("title", "研究报告"))
    set_run_font(r, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=22, bold=True)

    info_fields = [
        ("课  程  名  称", meta.get("course", "")),
        ("学  生  姓  名", meta.get("author", "")),
        ("学          号", meta.get("student_id", "")),
        ("完  成  日  期", meta.get("date", "")),
    ]
    for label, val in info_fields:
        if not val:
            continue
        p_info = doc.add_paragraph()
        p_info.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_info.paragraph_format.space_before = Pt(6)
        p_info.paragraph_format.space_after = Pt(6)
        r1 = p_info.add_run(f"{label}：")
        set_run_font(r1, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=14, bold=True)
        r2 = p_info.add_run(f"  {val}  ")
        set_run_font(r2, cn_font=style["cn_font"], en_font=style["en_font"], size_pt=14)
        r2.font.underline = True

    doc.add_page_break()


def configure_styles(doc: Document, style: Dict[str, Any]):
    normal = doc.styles["Normal"]
    normal.font.name = style["en_font"]
    normal.font.size = Pt(style["body_size_pt"])
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), style["cn_font"])

    for lvl, sz, is_bold, align in [
        ("Heading 1", style["h1_size_pt"], style["h1_bold"], WD_ALIGN_PARAGRAPH.CENTER),
        ("Heading 2", style["h2_size_pt"], style["h2_bold"], WD_ALIGN_PARAGRAPH.LEFT),
        ("Heading 3", style["h3_size_pt"], style["h3_bold"], WD_ALIGN_PARAGRAPH.LEFT),
    ]:
        st = doc.styles[lvl]
        st.font.name = style["en_font"]
        st.font.size = Pt(sz)
        st.font.bold = is_bold
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.alignment = align
        st.paragraph_format.first_line_indent = Pt(0)
        st.paragraph_format.keep_with_next = True
        st_rPr = st.element.get_or_add_rPr()
        st_rFonts = st_rPr.find(qn("w:rFonts"))
        if st_rFonts is None:
            st_rFonts = OxmlElement("w:rFonts")
            st_rPr.insert(0, st_rFonts)
        st_rFonts.set(qn("w:eastAsia"), style["heading_font"])
        st_rFonts.set(qn("w:ascii"), style["en_font"])
        st_rFonts.set(qn("w:hAnsi"), style["en_font"])
        st_pPr = st.element.get_or_add_pPr()
        pBdr = st_pPr.find(qn("w:pBdr"))
        if pBdr is not None:
            st_pPr.remove(pBdr)

    # Tighten built-in TOC styles cleanly so single-page TOCs don't spill 3-4 lines
    for toc_lvl in ("TOC 1", "TOC 2", "TOC 3"):
        try:
            tst = doc.styles[toc_lvl]
        except KeyError:
            continue
        tst.font.name = style["en_font"]
        tst.font.size = Pt(style.get("toc_size_pt", 10.5))
        tst.paragraph_format.space_before = Pt(1 if toc_lvl == "TOC 1" else 0)
        tst.paragraph_format.space_after = Pt(1.5)
        tst.paragraph_format.line_spacing = style.get("toc_line_spacing", 1.12)
        trPr = tst.element.get_or_add_rPr()
        trFonts = trPr.find(qn("w:rFonts"))
        if trFonts is None:
            trFonts = OxmlElement("w:rFonts")
            trPr.insert(0, trFonts)
        trFonts.set(qn("w:eastAsia"), style["cn_font"])


def setup_section_layout(section, style: Dict[str, Any], header_text: str = "", show_page_num: bool = False, restart_page_num: bool = False):
    m = style.get("margins", {})
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(m.get("top_cm", 2.54))
    section.bottom_margin = Cm(m.get("bottom_cm", 2.54))
    section.left_margin = Cm(m.get("left_cm", 2.8))
    section.right_margin = Cm(m.get("right_cm", 2.8))
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.5)

    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False

    hdr = section.header
    hdr.paragraphs[0].text = ""
    if header_text:
        hp = hdr.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = hp.add_run(header_text)
        set_run_font(r, cn_font=style["cn_font"], en_font=style["en_font"], size_pt=9.5, color=RGBColor(100, 100, 100))
        if style.get("header_rule", False):
            pPr = hp._p.get_or_add_pPr()
            pPr.append(parse_xml(
                f'<w:pBdr {nsdecls("w")}>'
                '  <w:bottom w:val="single" w:sz="4" w:space="4" w:color="999999"/>'
                "</w:pBdr>"
            ))

    ftr = section.footer
    ftr.paragraphs[0].text = ""
    if show_page_num:
        fp = ftr.paragraphs[0]
        align_map = {"right": WD_ALIGN_PARAGRAPH.RIGHT, "left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER}
        fp.alignment = align_map.get(style.get("page_num_align", "right"), WD_ALIGN_PARAGRAPH.RIGHT)
        add_page_number_field(fp, style)

    if restart_page_num:
        sectPr = section._sectPr
        pgNumType = sectPr.find(qn("w:pgNumType"))
        if pgNumType is not None:
            sectPr.remove(pgNumType)
        sectPr.append(parse_xml(f'<w:pgNumType {nsdecls("w")} w:start="1"/>'))


def load_style(style_json: Path = None) -> Dict[str, Any]:
    style = json.loads(json.dumps(DEFAULT_STYLE))
    if style_json and style_json.exists():
        custom = json.loads(style_json.read_text(encoding="utf-8"))
        for k, v in custom.items():
            if k == "margins" and isinstance(v, dict):
                style["margins"].update(v)
            else:
                style[k] = v
    return style


def apply_line_spacing(pf, val):
    if isinstance(val, (int, float)) and val >= 8.0:
        pf.line_spacing = Pt(val)
    else:
        pf.line_spacing = float(val)


def build_docx(md_path: Path, out_docx: Path, style: Dict[str, Any]):
    md_text = md_path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(md_text)
    base_dir = md_path.parent

    doc = Document()
    configure_styles(doc, style)
    setup_section_layout(doc.sections[0], style, header_text="", show_page_num=False)

    if meta.get("title"):
        add_cover_page(doc, meta, style)

    lines = body.splitlines()
    i = 0
    in_refs = False
    in_abstract = False
    first_chapter_seen = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            p_code = doc.add_paragraph()
            p_code.paragraph_format.left_indent = Pt(12)
            p_code.paragraph_format.right_indent = Pt(12)
            p_code.paragraph_format.space_before = Pt(4)
            p_code.paragraph_format.space_after = Pt(6)
            p_code.paragraph_format.line_spacing = 1.15
            r = p_code.add_run("\n".join(code_lines))
            set_run_font(r, cn_font=style["cn_font"], en_font="Consolas", size_pt=9.0)
            continue

        if stripped.startswith("$$"):
            math_lines = []
            if stripped.endswith("$$") and len(stripped) > 4:
                math_lines.append(stripped[2:-2].strip())
                i += 1
            else:
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("$$"):
                    math_lines.append(lines[i].strip())
                    i += 1
                i += 1
            p_eq = doc.add_paragraph()
            p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_eq.paragraph_format.space_before = Pt(6)
            p_eq.paragraph_format.space_after = Pt(6)
            p_eq.paragraph_format.first_line_indent = Pt(0)
            add_math_runs(p_eq, " ".join(math_lines), cn_font=style["cn_font"], size_pt=11.5)
            continue

        m_h = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if m_h:
            level = len(m_h.group(1))
            title = m_h.group(2).strip()

            if level == 1 and (title == "摘要" or title.lower() == "abstract"):
                in_refs = False
                in_abstract = True
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(14)
                r = p.add_run("摘  要" if title == "摘要" else title)
                set_run_font(r, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=style["h1_size_pt"], bold=style["h1_bold"])
                clear_paragraph_borders(p)
                i += 1
                continue

            if level == 1 and (title == "目录" or title.lower() in ("table of contents", "contents")):
                in_abstract = False
                doc.add_page_break()
                add_toc_field(doc, style)
                i += 1
                continue

            if level == 1 and not first_chapter_seen and title not in ("摘要", "目录") and title.lower() not in ("abstract", "table of contents", "contents"):
                first_chapter_seen = True
                in_abstract = False
                sec = doc.add_section(WD_SECTION.NEW_PAGE)
                setup_section_layout(
                    sec, style,
                    header_text=meta.get("header", meta.get("title", "")),
                    show_page_num=True,
                    restart_page_num=True,
                )
            elif level == 1 and first_chapter_seen:
                if style.get("chapter_page_break", True) or title.startswith("附录") or title.lower().startswith("appendix"):
                    doc.add_page_break()

            in_refs = title.startswith("参考文献") or title.lower() in ("references", "bibliography")
            style_name = f"Heading {level}"
            p = doc.add_paragraph(style=style_name)
            clear_paragraph_borders(p)
            if level == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(14)
                sz, is_b = style["h1_size_pt"], style["h1_bold"]
            elif level == 2:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(6)
                sz, is_b = style["h2_size_pt"], style["h2_bold"]
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(4)
                sz, is_b = style["h3_size_pt"], style["h3_bold"]
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(title)
            set_run_font(r, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=sz, bold=is_b)
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            data_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                data_rows.append(row_cells)
                i += 1

            ncols = len(header_cells)
            tbl = doc.add_table(rows=1 + len(data_rows), cols=ncols)
            style_three_line_table(tbl)

            t_font_sz = 8.5 if ncols >= 8 else (9.5 if ncols >= 6 else 10.5)

            for c_idx, h_txt in enumerate(header_cells):
                p_c = tbl.rows[0].cells[c_idx].paragraphs[0]
                p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_c.paragraph_format.space_before = Pt(1)
                p_c.paragraph_format.space_after = Pt(1)
                p_c.paragraph_format.line_spacing = 1.15
                r = p_c.add_run(h_txt)
                set_run_font(r, cn_font=style["table_font_cn"], en_font=style["en_font"], size_pt=t_font_sz, bold=True)

            for r_idx, row_vals in enumerate(data_rows, start=1):
                for c_idx in range(min(ncols, len(row_vals))):
                    val = row_vals[c_idx]
                    p_c = tbl.rows[r_idx].cells[c_idx].paragraphs[0]
                    is_num_like = bool(re.match(r"^[\-\+]?\d[\d.,%\s±]*$", val))
                    p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER if (c_idx > 0 or is_num_like) else WD_ALIGN_PARAGRAPH.LEFT
                    p_c.paragraph_format.space_before = Pt(1)
                    p_c.paragraph_format.space_after = Pt(1)
                    p_c.paragraph_format.line_spacing = 1.15
                    add_formatted_runs(p_c, val, cn_font=style["table_font_cn"], en_font=style["en_font"], size_pt=t_font_sz, allow_cite_sup=False)

            p_sp = doc.add_paragraph()
            p_sp.paragraph_format.space_before = Pt(0)
            p_sp.paragraph_format.space_after = Pt(4)
            continue

        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            _, img_rel = m_img.group(1), m_img.group(2).strip()
            img_path = Path(img_rel)
            if not img_path.is_absolute():
                img_path = (base_dir / img_rel).resolve()
            if img_path.exists():
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(6)
                p_img.paragraph_format.space_after = Pt(3)
                p_img.paragraph_format.keep_with_next = True
                run_img = p_img.add_run()
                is_app = ("appendix" in img_path.name.lower() or "screenshot" in img_path.name.lower())
                width_cm = style.get("appendix_fig_width_cm", 14.8) if is_app else style.get("fig_width_cm", 14.2)
                run_img.add_picture(str(img_path), width=Cm(width_cm))
            else:
                p_miss = doc.add_paragraph(f"[图片未找到: {img_rel}]")
                p_miss.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue

        if is_true_table_caption(lines, i):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(stripped)
            set_run_font(r, cn_font=style["caption_font_cn"], en_font=style["en_font"], size_pt=10.5, bold=False)
            i += 1
            continue

        if is_true_figure_caption(stripped):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(10)
            r = p.add_run(stripped)
            set_run_font(r, cn_font=style["caption_font_cn"], en_font=style["en_font"], size_pt=10.5, bold=False)
            i += 1
            continue

        if stripped.startswith("**关键词**") or stripped.startswith("关键词："):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.first_line_indent = Pt(0)
            apply_line_spacing(p.paragraph_format, 1.5 if in_abstract else style["line_spacing"])
            clean_kw = stripped.replace("**关键词：**", "").replace("**关键词**：", "").replace("关键词：", "").strip()
            r1 = p.add_run("关键词：")
            set_run_font(r1, cn_font=style["heading_font"], en_font=style["en_font"], size_pt=style["body_size_pt"], bold=True)
            r2 = p.add_run(clean_kw)
            set_run_font(r2, cn_font=style["cn_font"], en_font=style["en_font"], size_pt=style["body_size_pt"])
            i += 1
            continue

        if in_refs and re.match(r"^\[\d+\]\s+", stripped):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Pt(21)
            p.paragraph_format.first_line_indent = Pt(-21)
            p.paragraph_format.line_spacing = 1.45
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            add_formatted_runs(p, stripped, cn_font=style["ref_font_cn"], en_font=style["en_font"], size_pt=style["ref_size_pt"], allow_cite_sup=False)
            i += 1
            continue

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Pt(style["first_line_indent_pt"])
        # Slightly tighter spacing on Abstract page so it fits cleanly on 1 page
        apply_line_spacing(p.paragraph_format, 1.5 if in_abstract else style["line_spacing"])
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3.0 if in_abstract else style["para_space_after_pt"])
        add_formatted_runs(p, stripped, cn_font=style["cn_font"], en_font=style["en_font"], size_pt=style["body_size_pt"], allow_cite_sup=not in_refs)
        i += 1

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))
    print(f"DOCX saved: {out_docx} (cn_font={style['cn_font']}, line_spacing={style['line_spacing']}, page_num={style['page_num_align']})")


def export_pdf_via_word(docx_path: Path, pdf_path: Path):
    import win32com.client
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(str(docx_path.resolve()))
        for toc in doc.TablesOfContents:
            toc.Update()
            toc.Range.ParagraphFormat.SpaceBefore = 0
            toc.Range.ParagraphFormat.SpaceAfter = 2
            toc.Range.ParagraphFormat.LineSpacingRule = 0  # wdLineSpaceSingle
            toc.Range.Font.Size = 10.5
        doc.Fields.Update()
        doc.Save()
        doc.SaveAs(str(pdf_path.resolve()), FileFormat=17)
        doc.Close(False)
        print(f"PDF saved: {pdf_path}")
    finally:
        word.Quit()


def main():
    parser = argparse.ArgumentParser(description="Build academic .docx (and optional .pdf) from Markdown.")
    parser.add_argument("--md", type=Path, help="Input Markdown file (required unless --pdf-only)")
    parser.add_argument("--docx", type=Path, required=True, help="Output (or input with --pdf-only) .docx path")
    parser.add_argument("--pdf", type=Path, help="Optional output .pdf path via Word COM")
    parser.add_argument("--style-json", type=Path, help="Optional style_config.json matching extracted reference typography")
    parser.add_argument("--pdf-only", action="store_true", help="Skip building .docx and only refresh TOC + export PDF via Word COM")
    args = parser.parse_args()

    style = load_style(args.style_json)
    if not args.pdf_only:
        if not args.md:
            parser.error("--md is required unless --pdf-only is set")
        build_docx(args.md, args.docx, style)
    if args.pdf:
        export_pdf_via_word(args.docx, args.pdf)


if __name__ == "__main__":
    main()
