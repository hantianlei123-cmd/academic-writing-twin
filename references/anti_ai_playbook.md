# Anti-AI Writing & Formatting Playbook (Curated Opt-In Catalog)

> **Usage Rule for the Agent**: Do NOT silently impose all rules in this file on a first-time user. During onboarding or when starting a new writing scenario, present the relevant categories below through the Grill-Me interview and confirm which rules the user wants to enable, adjust, waive, or mark as `[LOCKED]` hard redlines. Record global defaults in `references/memory/core/active_rules.md` and persona-specific overrides in `references/memory/personas/<persona_id>/rules_override.md`.

---

## Category A: Formatting Anti-AI Guardrails (格式去 AI 味)

1. **A1. Zero Heading Underlines / Decorative Rules (`严禁标题下横线`)**
   - Never add horizontal divider lines (`---`, `border-bottom`) under chapter or section headings. Many Markdown-to-PDF/Word converters add a thin gray line under H1/H2 by default—explicitly disable it.
2. **A2. Plain Academic Tables (`朴素学术三线表`)**
   - Use standard academic three-line tables (`三线表`: top heavy border 1.5pt, header bottom 0.75pt, bottom heavy border 1.5pt, no vertical lines, no gray/colored card backgrounds, no alternating zebra stripes).
   - Never use callout boxes, shaded tip cards, or emojis in academic documents.
3. **A3. Natural, Non-Formulaic Directory Headings (`拒绝“XX与XX”目录工厂`)**
   - Avoid stacking symmetric paired titles like `A与B` / `A及B` across the Table of Contents (a strong AI tell).
   - Recommended ceiling: no more than **20%–25%** of headings may contain `与`/`及`. Prefer direct, focused single-theme headings (e.g., `缺失特征分析`, `时间缺失长度的影响`, `下游模型预测验证`) with varied phrasing.
4. **A4. Authentic Section Granularity (`拒绝过度细分`)**
   - Do not create a heading for a 3-line stub. Every lowest-level heading should carry substantive multi-paragraph discussion or integrated figure/table analysis.

---

## Category B: Punctuation & Lexical Guardrails (标点与用词去 AI 味)

5. **B1. No Parenthetical English Clutter (`禁用高频“中文（English）”夹注`)**
   - Avoid AI's habit of stuffing parenthetical English translations everywhere (e.g., `准确率（Accuracy）`, `平均绝对误差（MAE）`, `标准差（SD）`, `箱线图（Boxplot）`).
   - Keep parentheses sparse across the entire paper. If an abbreviation like `GDP` or `MAE` is standard in the discipline, introduce it naturally in prose once without repeating parenthetical pairs.
6. **B2. Strict Em-Dash & Quotation Restraint (`严控破折号与引号`)**
   - Keep em-dashes (`——`) near zero in body prose (max 0–2 across a whole report).
   - Avoid wrapping ordinary concepts in scare quotes (`“”`) for emphasis; reserve quotation marks strictly for genuine verbatim quotes, policy titles, or specialized terms on first definition.
7. **B3. Anti-Cliché Lexicon (`禁用高频 AI 套话`)**
   - Avoid robotic transitions and stock AI phrases:
     - `综上所述`、`总而言之`、`值得注意的是`、`不可否认的是`、`显而易见`
     - `在当今……时代背景下`、`犹如一把双刃剑`、`具有重要的现实意义与深远影响`（空泛吹捧）
     - Repetitive `不仅……而且……`、`一方面……另一方面……` symmetries across consecutive paragraphs
   - Replace with plain, concrete academic phrasing grounded in the actual data or mechanism.

---

## Category C: Prose Flow & Paragraph Completeness (段落与行文去 AI 味)

8. **C1. Complete Sentences & Cohesive Paragraphs (`完整成段，拒绝碎句与大纲化`)**
   - Every sentence must be grammatically complete; never write telegraphic fragments.
   - Every paragraph must express one complete, cohesive idea (typically 3–6 sentences, roughly 120–320 Chinese characters).
   - Never split a single sentence into an isolated paragraph unless it is a formal transition lead-in directly introducing a table/figure/equation.
9. **C2. Zero Outline/Bullet-List Prose in Main Body (`正文禁用大纲式分点堆砌`)**
   - Do not write body analysis as bulleted lists (`- **维度一**：……`) or numbered short-fragment stubs. Convert multi-point discussions into flowing prose paragraphs using natural connectors (`首先`、`其次`、`此外`、`进一步来看`), reserving concise numbered items `(1)(2)(3)` only when genuinely enumerating distinct recommendations or formal hypotheses.
10. **C3. Natural Human Pacing (`自然行文节奏`)**
    - Vary sentence length and paragraph openings organically. Anchor claims in concrete numbers and interpretive reasoning rather than abstract summaries.

---

## Category D: Citations, References & Reproducibility Rigor (引用与学术规范)

11. **D1. Superscript In-Text Citations with 1-to-1 Alignment (`上标引用一一对应`)**
    - Use superscript square brackets `[1]` placed cleanly inside/at the end of the cited clause (before the final period when citing the preceding sentence).
    - Order citations strictly by first appearance in the main text (`[1]`, `[2]`, `[3]`...) and ensure 100% 1-to-1 correspondence with the References section (zero uncited references, zero missing references).
12. **D2. Uniform Reference Format — Strip Mixed DOI/URL (`参考文献格式高度统一`)**
    - Follow GB/T 7714 (or the target journal/school standard) uniformly across all entries.
    - If some entries have DOI/URL and others do not, **remove all DOIs and URLs** so every reference shares the same clean, uniform structure.
13. **D3. Visual & Reproducibility Evidence (`图表充分 + 运行可核验`)**
    - Analytical reports must include genuine data visualizations (e.g., before/after histograms, boxplots, comparison charts) interpreted directly in prose.
    - When required by a course/evaluator, attach genuine code execution screenshots (e.g., Jupyter Notebook / terminal outputs) in an Appendix to verify reproducibility.
    - Do **not** automatically add an AI-usage disclosure section (`人工智能工具使用说明`) unless the user explicitly asks for one.
