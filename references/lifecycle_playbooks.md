# Lifecycle-Stage Playbooks & Tailored Grill-Me Question Trees

Classify the user's current stage BEFORE planning or asking questions. Never apply a revision questionnaire to a blank-slate writer, and never force a brainstorming interview onto someone who only wants final typesetting.

> **Direct-Entry Principle (Even for First-Time L0 Users)**: Users do **NOT** need to start from S0 (blank ideation) or S4 (full twin training). Even on their very first use, recognize intent and jump straight into their requested stage (e.g., jumping directly into S2 to revise an existing draft or S3 to typeset). Inside that stage, scan what is missing and ask **only the necessary prerequisite questions** one at a time (e.g., whether they have a reference style/format, which opt-in anti-AI rules they want, immutable constraints, target page count/output format).

> **Hard Consent Gate & Layer-Labeled Automatic Memory Hook (Applies to ALL Stages S0–S4)**: Never run unapproved extraction (`extract_format.py` or `extract_voice_stats.py` or style/rule distillation), never make unapproved formatting/content-policy adjustments, and never write to `references/memory/` silently. **Immediately after every completed extraction or user-driven style/format/structure adjustment**, automatically call `ask_question` (`is_multi_select: true`) listing each candidate rule with its recommended target layer (`[→ Layer 1 Core]`, `[→ Layer 1 Core [LOCKED]]`, or `[→ Layer 2 <persona_id>]`) plus `"以上全部暂不写入，仅作本次 Layer 3 临时规则"`, and commit strictly the items the user approves.

---

## Quick Stage Router

If the user's prompt does not clearly specify their stage, ask ONE routing question first (adapting the `(Recommended)` option based on `twin_meta.md` and attached files):
- **S0 (空白起步 / 选题立意)**: 还没动笔，只有课程要求、题目方向或原始数据，希望一起定选题、搭框架、规划实验/论据。
- **S1 (提纲共创 / 从零撰写)**: 已有思路、提纲或实验结果，准备按章节从零写出初稿并排版。
- **S2 (初稿调整 / 重构去AI味)**: 已有草稿或 AI 初版，希望诊断问题、丰富深度、去除 AI 味或按个人风格重构重写。
- **S3 (终稿打磨 / 排版质检)**: 正文已基本定稿，主要需要规范 Word/PDF/LaTeX 排版、三线表、上标引用与参考文献质检。
- **S4 (纯分身训练 / 资料录入 / 新建分身)**: 暂时不写新稿，先通过历史文档、录音或对话训练 Layer 1 Core，或新建/克隆/校准某个 Layer 2 专属分身。
- **S5 (分层记忆与多分身管理 / 提权锁定 / 回滚)**: 查看所有分身列表与合并生效视图（标明 `[LOCKED Core]` / `[Inherited Core]` / `[Persona Override]`）、提权规则至全局 Core、锁定/解锁 `[LOCKED]` 红线、校验冲突、回滚快照或重置 L0。

---

## Stage S0: Blank-Slate Ideation & Proposal (`还没开始写`)

### Planning Blueprint
1. Clarify assignment/publication context, reader/reviewer priorities, and available raw assets (data, literature, code).
2. Co-design core research question, analytical angle, and feasible evidence/experiment plan.
3. Build a clean, varied, non-formulaic chapter outline (checking against `active_rules.md` such as heading `与`/`及` limits).
4. Decide whether to hand off the proposal/outline now or seamlessly transition into **Stage S1**.

### Tailored Grill-Me Question Sequence (Ask One at a Time)
1. **Context & Audience**: Who is grading/reviewing this (course instructor, thesis committee, journal reviewer), and what do they value most (methodological rigor, empirical richness, policy insight, or code reproducibility)? *(Skip redundant sub-questions if already in `personas/<id>/style_delta.md` or uploaded rubric/audio!)*
2. **Assets & Scope**: What raw materials do you already have (dataset, code, literature list, or purely conceptual topic), and what is the realistic scope/length target?
3. **Research Angle & Claim**: Present 2–3 concrete candidate research angles/hypotheses (aligned with `thinking_and_argument.md`) and ask which direction fits the user's intent best.
4. **Evidence & Experiment Plan**: Confirm which empirical checks, comparisons, or visualizations are essential vs. optional bonus depth.
5. **Outline & Anti-AI Opt-In Check**: Present a clean proposed outline; if `L0`, run the opt-in Anti-AI playbook confirmation; if `L1+`, confirm only delta rules for this new genre.

---

## Stage S1: Outline & Section Co-Writing (`有思路或结果，从零写稿`)

### Planning Blueprint
1. Audit/align the outline and map every table, figure, and citation to its exact section.
2. Confirm drafting cadence (collaborative chapter-by-chapter checkpoints vs. complete end-to-end draft).
3. Select target output format (`Word+PDF+MD` / `Word only` / `MD only` / `LaTeX+PDF`).
4. Draft in the user's confirmed voice + thinking style → build deliverable → run `audit_paper.py` + visual PDF inspection.

### Tailored Grill-Me Question Sequence (Ask One at a Time)
1. **Storyline & Emphasis**: Among your planned sections/results, which findings are the centerpiece to expand deeply, and which are supporting background to keep compact?
2. **Drafting Cadence**: Do you want to **co-write section-by-section** (approve Chapter 1 voice before writing Chapters 2–5—great for L0/L1 calibration!) or **generate a full cohesive draft** directly?
3. **Register & Density Check** *(L1+ adaptive)*: Propose the active Layer 2 persona's `style_delta.md` & `format_specs/` defaults and ask whether to keep current pacing, override for this task, or clone a new persona.
4. **Output Format Selection**: Let the user pick among the 4 deliverable formats in `output_formats.md`.

---

## Stage S2: Draft Revision, Enrichment & Regeneration (`已有初稿 / 调整重构`)

### Planning Blueprint
1. **Diagnose First (Before Asking!)**: Inspect the existing draft (run `audit_paper.py` if MD/DOCX, or read PDF/audio) and surface a compact **Diagnostic Card**:
   - Style AI tells (choppy paragraphs, clichés, punctuation/bracket clutter)
   - Format AI tells (heading underlines, `XX与XX` TOC spam, boxed gray tables, mixed DOI/URL refs)
   - Content/evidence gaps (missing comparisons, thin critique, missing visuals or appendix evidence)
2. Lock **immutable constraints** (e.g., methods/data/findings that must NOT change) and choose **surgical polish vs. clean from-scratch regeneration**.
3. Confirm enrichment scope (e.g., running new plots/models from local data vs. text-only restructuring).
4. Execute regeneration/revision → build → run `audit_paper.py` + visual inspection → iterate until clean.

### Tailored Grill-Me Question Sequence (Ask One at a Time)
1. **Revision Mode & Hard Constraints**: Present the Diagnostic Card; confirm whether to **regenerate cleanly from scratch** (recommended for heavy AI drafts) or do **targeted section edits**, and lock anything that must remain unchanged.
2. **Asset Boundary**: If enrichment is wanted, confirm whether original data/code/figures are accessible locally (read-only) or strictly bounded to the uploaded draft.
3. **Enrichment Tier**: Offer clear tiers (comprehensive upgrade with new evidence/visuals vs. structural & stylistic rewrite only vs. full degree-thesis packaging).
4. **Profile & Anti-AI Calibration**: Confirm extracted style traits & any new user-specific pet peeves; pick output format.

---

## Stage S3: Final Typesetting, Citation & Compliance Audit (`终稿排版与质检`)

### Planning Blueprint
1. Run `audit_paper.py` + manual scan on the near-final manuscript.
2. Separate **Zero-Wording-Change Fixes** (three-line tables, heading borders, superscript `[n]`, uniform GB/T 7714 refs, page numbers, TOC, math rendering) from **Optional Micro-Prose Fixes** (typos, single-sentence fragments, stray clichés).
3. Build final `.docx`/`.pdf`/`.tex`, audit XML + render every PDF page for visual QA.

### Tailored Grill-Me Question Sequence (Ask One at a Time)
1. **Prose Freeze Boundary**: Strictly freeze wording (touch formatting/citations/typos only), or allow light de-AI smoothing on flagged sentences?
2. **Target Format & Template Spec**: Confirm output format and institutional/journal rules (e.g., whether DOIs should be stripped for uniformity or retained for a journal).
3. **Citation / Missing-Evidence Check**: Surface any mismatched citations, uncited references, or orphan captions for quick confirmation before final build.

---

## Stage S4: Pure Twin Training, Persona Creation & Calibration (`仅训练 / 新建分身`)

### Planning Blueprint
1. Confirm whether training **Layer 1 Global Core** (universal personal habits) or a specific **Layer 2 Persona** (create blank via `twin_manager.py create`, clone via `twin_manager.py clone`, or calibrate an existing persona).
2. Ingest uploaded docs, recordings, or chat notes via `multimodal_extraction_guide.md` (strictly after Gate 1 confirmation).
3. Distill signals across Layer 1 Core (`style_dna.md`, `thinking_and_argument.md`, `active_rules.md`) and Layer 2 Persona (`style_delta.md`, `rules_override.md`, `format_specs/`)—never dumping full texts.
4. Walk through conflicts, quarantined flaws, opt-in Anti-AI rules, and any `[LOCKED]` hard redline nominations one question at a time.
5. Present layer-labeled multi-select commit card → snapshot → write strictly confirmed items → run `twin_manager.py validate --all`.

---

## Stage S5: Layered Memory & Multi-Persona Governance (`查看 / 管理多分身与分层记忆`)

### Planning Blueprint
1. Run `python scripts/twin_manager.py list`, `status --persona <active_id>`, and `validate --all` to present a 100% transparent merged dashboard showing Layer 1 Core, all Layer 2 Personas, line counts vs. 120-line budget, and every effective rule tagged `[LOCKED Core]` / `[Inherited Core]` / `[Persona Override]` / `[Persona Only]`.
2. Ask ONE question via `ask_question` on what the user wants to do: keep as-is, create/clone/delete a Layer 2 persona, promote a rule from a persona up to Core (`promote`), lock/unlock a Core `[LOCKED]` redline (`lock` / `unlock`), delete/edit specific entries, rollback to a timestamped snapshot (`rollback`), or reset cleanly to L0 (`reset-l0 --yes`).
3. Every write command auto-snapshots before mutating; always run `twin_manager.py validate --all` afterward.
