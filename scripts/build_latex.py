#!/usr/bin/env python3
"""
Academic XeLaTeX (.tex) Builder for `academic-writing-twin`.
Converts structured academic Markdown into clean publication-ready XeLaTeX
using `ctexart`, `booktabs` three-line tables (zero vertical rules), superscript
citations, clean figures, and uniform GB/T 7714 bibliography.
"""

import argparse
import re
from pathlib import Path
from typing import Dict, List, Tuple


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


def esc_tex(text: str) -> str:
    """Escape LaTeX specials outside inline math $...$."""
    parts = re.split(r"(\$[^$\n]+\$)", text)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(part)
            continue
        s = part.replace("\\", r"\textbackslash{}")
        for ch, rep in [("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_")]:
            s = s.replace(ch, rep)
        # Convert **bold**, *italic*, `code`, and ^[n]^ superscript citations
        s = re.sub(r"\*\*([^*]+)\*\*", r"\\textbf{\1}", s)
        s = re.sub(r"\*([^*]+)\*", r"\\textit{\1}", s)
        s = re.sub(r"`([^`]+)`", r"\\texttt{\1}", s)
        s = re.sub(r"\^\[(\d+(?:[,，\-–]\d+)*)\]\^", r"\\textsuperscript{[\1]}", s)
        out.append(s)
    return "".join(out)


def build_latex(md_path: Path, out_tex: Path):
    md_text = md_path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(md_text)

    title = esc_tex(meta.get("title", "学术研究报告"))
    author = esc_tex(meta.get("author", ""))
    date = esc_tex(meta.get("date", r"\today"))

    tex_lines: List[str] = [
        r"\documentclass[UTF8,a4paper,12pt]{ctexart}",
        r"\usepackage{geometry}",
        r"\geometry{left=2.5cm,right=2.5cm,top=2.5cm,bottom=2.5cm}",
        r"\usepackage{booktabs,graphicx,amsmath,amssymb,hyperref,caption}",
        r"\hypersetup{hidelinks}",
        r"\linespread{1.35}",
        f"\\title{{{title}}}",
        f"\\author{{{author}}}",
        f"\\date{{{date}}}",
        r"\begin{document}",
        r"\maketitle",
    ]

    lines = body.splitlines()
    i = 0
    in_refs = False
    pending_table_caption = None

    while i < len(lines):
        st = lines[i].strip()
        if not st:
            i += 1
            continue

        if st.startswith("$$"):
            math_lines = []
            if st.endswith("$$") and len(st) > 4:
                math_lines.append(st[2:-2].strip())
                i += 1
            else:
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("$$"):
                    math_lines.append(lines[i].strip())
                    i += 1
                i += 1
            tex_lines.append(r"\begin{equation*}")
            tex_lines.append(" ".join(math_lines))
            tex_lines.append(r"\end{equation*}")
            continue

        m_h = re.match(r"^(#{1,3})\s+(.+)$", st)
        if m_h:
            lvl = len(m_h.group(1))
            htxt = m_h.group(2).strip()
            if in_refs and lvl == 1:
                tex_lines.append(r"\end{thebibliography}")
                in_refs = False
            if htxt == "目录" or htxt.lower() in ("table of contents", "contents"):
                tex_lines.append(r"\tableofcontents")
                tex_lines.append(r"\newpage")
                i += 1
                continue
            if htxt == "摘要" or htxt.lower() == "abstract":
                tex_lines.append(f"\\section*{{{esc_tex(htxt)}}}")
                i += 1
                continue
            if htxt.startswith("参考文献") or htxt.lower() in ("references", "bibliography"):
                in_refs = True
                tex_lines.append(r"\begin{thebibliography}{99}")
                i += 1
                continue
            cmd = {1: "section", 2: "subsection", 3: "subsubsection"}[lvl]
            tex_lines.append(f"\\{cmd}{{{esc_tex(htxt)}}}")
            i += 1
            continue

        if re.match(r"^表\s*\d+\.\d+\s+", st) and not st.endswith(("。", "！", "？")) and len(st) <= 50:
            pending_table_caption = re.sub(r"^表\s*\d+\.\d+\s+", "", st)
            i += 1
            continue

        if st.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in st.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            col_spec = "l" + "c" * (len(headers) - 1)
            tex_lines.append(r"\begin{table}[htbp]")
            tex_lines.append(r"\centering")
            if pending_table_caption:
                tex_lines.append(f"\\caption{{{esc_tex(pending_table_caption)}}}")
                pending_table_caption = None
            tex_lines.append(f"\\begin{{tabular}}{{{col_spec}}}")
            tex_lines.append(r"\toprule")
            tex_lines.append(" & ".join(esc_tex(h) for h in headers) + r" \\")
            tex_lines.append(r"\midrule")
            for r in rows:
                tex_lines.append(" & ".join(esc_tex(c) for c in r[: len(headers)]) + r" \\")
            tex_lines.append(r"\bottomrule")
            tex_lines.append(r"\end{tabular}")
            tex_lines.append(r"\end{table}")
            continue

        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", st)
        if m_img:
            alt, rel = m_img.group(1), m_img.group(2).strip()
            cap = alt
            if i + 1 < len(lines) and re.match(r"^(图\s*\d+\.\d+|附图\s*\d+)\s+", lines[i + 1].strip()):
                cap = re.sub(r"^(图\s*\d+\.\d+|附图\s*\d+)\s+", "", lines[i + 1].strip())
                i += 1
            tex_lines.append(r"\begin{figure}[htbp]")
            tex_lines.append(r"\centering")
            tex_lines.append(f"\\includegraphics[width=0.82\\textwidth]{{{rel}}}")
            tex_lines.append(f"\\caption{{{esc_tex(cap)}}}")
            tex_lines.append(r"\end{figure}")
            i += 1
            continue

        if in_refs and re.match(r"^\[(\d+)\]\s+", st):
            m_r = re.match(r"^\[(\d+)\]\s+(.+)$", st)
            tex_lines.append(f"\\bibitem{{ref{m_r.group(1)}}} {esc_tex(m_r.group(2))}")
            i += 1
            continue

        tex_lines.append(esc_tex(st) + "\n")
        i += 1

    if in_refs:
        tex_lines.append(r"\end{thebibliography}")
    tex_lines.append(r"\end{document}")

    out_tex.parent.mkdir(parents=True, exist_ok=True)
    out_tex.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")
    print(f"TEX saved: {out_tex}")


def main():
    parser = argparse.ArgumentParser(description="Build clean XeLaTeX (.tex) from Markdown.")
    parser.add_argument("--md", type=Path, required=True, help="Input Markdown file")
    parser.add_argument("--tex", type=Path, required=True, help="Output .tex file")
    args = parser.parse_args()
    build_latex(args.md, args.tex)


if __name__ == "__main__":
    main()
