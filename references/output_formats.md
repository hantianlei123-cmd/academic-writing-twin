# Output Format Options & Build Pipelines

Always let the user pick their preferred deliverable format for each writing task.

| Option | Deliverables | Recommended Toolchain | When to Choose |
| :--- | :--- | :--- | :--- |
| **1. Word + Preview PDF + Markdown** *(Default Recommended)* | `<name>.md`, `<name>.docx`, `<name>.pdf` | Draft in clean Markdown → build `.docx` via `scripts/build_docx.py` → export `.pdf` via LibreOffice (`soffice --headless --convert-to pdf`) or Word COM → audit & inspect PDF page PNGs | University course reports, theses, and editable submissions requiring visual verification |
| **2. Word Only (`.docx`)** | `<name>.docx` | Draft internally → build `.docx` via `scripts/build_docx.py` → audit `.docx` directly | User only wants a final Word file without extra source files |
| **3. Structured Markdown Only (`.md`)** | `<name>.md` (plus `figures/` if applicable) | Draft clean Markdown → audit via `scripts/audit_paper.py --md` | User plans to paste into their own Word template, Notion, or Docs |
| **4. LaTeX + PDF (`.tex` + `.pdf`)** | `<name>.tex` (+ `.pdf` if `xelatex` installed) | Draft clean Markdown → generate XeLaTeX via `scripts/build_latex.py` (`ctexart`, `booktabs` three-line tables, superscript citations) → audit via `scripts/audit_paper.py --md <in.md> --tex <out.tex> --rules ...` → compile with `xelatex` if available | CS/Math/Statistics papers or journal submissions requiring LaTeX |

## Visual Verification Requirement (for PDF / Word / LaTeX)

Whenever a rendered document (`.docx` or `.pdf`) is produced:
1. Render every page of the PDF to PNG (using PyMuPDF `fitz` or `pdf2image`).
2. Visually inspect pages for:
   - Stray heading underlines or colored boxes
   - Orphaned headings or awkward table splits across pages
   - Clipped text, overlapping chart labels, or blurry figures
   - True three-line table rendering (top/mid/bottom rules only, zero vertical borders)
   - Superscript citation placement and consistent headers/footers
