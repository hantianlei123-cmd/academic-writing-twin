# `academic-writing-twin`

**Three-Layer Hierarchical, Multi-Persona Academic Paper & Report Writing Digital Twin Skill**  
**三层分层记忆 · 多分身协同 · 全生命周期学术论文与研究报告写作数字分身 Skill**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Agent Skill](https://img.shields.io/badge/Spec-SKILL.md-green.svg)](./SKILL.md)
[![Edition](https://img.shields.io/badge/Edition-L0%20Clean%20Cold%20Start-brightgreen.svg)](#)

> Compatible with **Google Antigravity**, **Claude Code**, **Cursor**, **Codex**, and any agent supporting the standard `SKILL.md` specification.  
> 本仓库为 **L0 纯净空白冷启动版**（空 `core/` + 空 `personas/`），不含任何预置个人记忆或隐私数据，安装即可从零培养属于你的多层学术写作分身。

---

## Why `academic-writing-twin`? / 核心亮点

Most writing skills rely on a single flat `VOICE.md` and prompt-only wishes that long-form models quickly forget. `academic-writing-twin` combines **hierarchical memory governance** with **6 runnable Python verification & build scripts**:

1. **Three-Layer Inheritance + `[LOCKED]` Hard Redlines（三层分层记忆与硬红线保护）**
   - **Layer 1 — Global Core (`references/memory/core/`)**: Your invariant personal voice, argumentation habits, and global rules—entered once and inherited by every persona. Supports `[LOCKED]` hard redlines that **no Layer 2 persona may override** (enforced programmatically by `twin_manager.py validate` and `audit_paper.py`).
   - **Layer 2 — Independent Personas (`references/memory/personas/<id>/`)**: Create or clone dedicated writing twins for different tracks (e.g., `course-report`, `thesis-cn`, `journal-en`, `internship-report`), storing only scenario-specific deltas, rule overrides, and typography specs.
   - **Layer 3 — Ephemeral Task Layer**: Single-paper instructor/reviewer requirements live strictly inside that paper's working directory and never pollute long-term memory.
2. **Three Unbreakable Consent Gates + Full Transparency（三条显式确认硬闸门 + 全透明查账）**
   - **No unapproved extraction**: Never silently extracts style or typography from your uploaded docs/audio.
   - **No unapproved adjustments**: Never silently alters fonts, toggles anti-AI rules, or adds/removes sections.
   - **Automatic post-action layer-labeled multi-select commit**: After every extraction or style/format adjustment, presents candidate rules tagged `[→ Layer 1 Core]`, `[→ Layer 1 Core [LOCKED]]`, or `[→ Layer 2 <persona>]` (plus ephemeral-only opt-out), snapshots before writing, and supports 1-click `rollback` or `reset-l0`.
3. **Closed-Loop Python Toolchain (Not Just Prompts)（6 个可执行脚本构成真闭环）**
   - `twin_manager.py`: Manage personas (`list` / `status` / `create` / `clone` / `delete` / `promote` / `lock` / `unlock` / `validate` / `snapshot` / `rollback` / `reset-l0`) with exact provenance tags (`[LOCKED Core]`, `[Inherited Core]`, `[Persona Override]`, `[Persona Only]`).
   - `audit_paper.py`: Dynamically merges Layer 1 Core + Layer 2 Persona rules to audit `.md`, `.docx` (XML borders, three-line tables, superscript citations, zero leaked LaTeX tokens), and `.tex` across Chinese & English papers.
   - `extract_format.py` & `extract_voice_stats.py`: Extract exact typography JSON (with automatic scanned-PDF detection) and quantitative stylometric voice metrics without dumping raw passages.
   - `build_docx.py` & `build_latex.py`: Generate clean academic Word/PDF (true three-line tables, math rendering, superscript citations, auto-TOC) or XeLaTeX (`ctexart` + `booktabs`).
4. **Direct Entry at Any Stage (`S0`–`S5`) + Adaptive Maturity (`L0`–`L3`)（任意节点直入，越用越懂你）**
   - Jump straight into `S0` (blank-slate ideation), `S1` (outline co-writing), `S2` (draft revision & de-AI), `S3` (final typesetting & audit), `S4` (pure twin training), or `S5` (memory inspection & rollback)—even on first use (`L0`), asking only missing prerequisites one question at a time.

---

## Architecture / 目录架构

```text
academic-writing-twin/
├── SKILL.md                                  # Core protocol: 3-layer memory, S0–S5 routing, 3 consent gates
├── README.md                                 # Bilingual documentation & installation guide
├── LICENSE                                   # MIT License
├── requirements.txt                          # Python dependencies
├── references/
│   ├── lifecycle_playbooks.md                # S0–S5 stage playbooks (direct entry from any node)
│   ├── onboarding_grill_tree.md              # L0–L3 adaptive Grill-Me interview & layer-labeled commit hook
│   ├── multimodal_extraction_guide.md        # Distill voice/thinking/format from docs, audio & chat (never dump full text)
│   ├── anti_ai_playbook.md                   # Opt-in Category A–D anti-AI & academic compliance catalog
│   ├── output_formats.md                     # Word+PDF+MD / Word-only / Markdown-only / LaTeX pipelines
│   └── memory/
│       ├── _templates/                       # Clean blank templates (`core_blank/` & `persona_blank/`)
│       ├── core/                             # Layer 1 Global Core (L0 blank on fresh clone)
│       └── personas/                         # Layer 2 Independent Personas (empty on fresh clone)
├── scripts/
│   ├── twin_manager.py                       # Multi-persona & 3-layer memory CLI (with [LOCKED] enforcement)
│   ├── audit_paper.py                        # Layered rule-driven auditor for MD / DOCX / LaTeX (CN + EN)
│   ├── extract_format.py                     # Typography & spacing extractor (.docx / .pdf + scanned-PDF guard)
│   ├── extract_voice_stats.py                # Quantitative CN/EN stylometric fingerprint extractor
│   ├── build_docx.py                         # Style-JSON driven academic Word/PDF builder
│   └── build_latex.py                        # XeLaTeX builder (ctexart + booktabs three-line tables)
└── tests/
    └── test_e2e.py                           # End-to-end automated test suite (5 suites, isolated sandbox)
```

---

## Quick Start / 安装与上手

### 1. Install Dependencies / 安装 Python 依赖

```bash
pip install -r requirements.txt
```

> **PDF Export Note / 跨平台 PDF 导出说明**:
> - **Windows**: Installing optional `pywin32` enables `build_docx.py --pdf-only` to refresh native Word TOC page numbers and export PDF via Word COM automatically.
> - **macOS / Linux**: Export `.docx` to PDF via LibreOffice (`soffice --headless --convert-to pdf <file.docx>`).

### 2. Install as an Agent Skill / 安装到你的 AI 助手

Clone directly into your agent's global skills folder:

```bash
# Google Antigravity (macOS / Linux)
git clone https://github.com/hantianlei123-cmd/academic-writing-twin.git ~/.gemini/config/skills/academic-writing-twin

# Google Antigravity (Windows PowerShell)
git clone https://github.com/hantianlei123-cmd/academic-writing-twin.git "$HOME\.gemini\config\skillscademic-writing-twin"

# Claude Code
git clone https://github.com/hantianlei123-cmd/academic-writing-twin.git ~/.claude/skills/academic-writing-twin
```

### 3. Verify Installation / 运行自动化自检

```bash
python tests/test_e2e.py
python scripts/twin_manager.py list
python scripts/twin_manager.py validate --all
```

---

## Everyday Prompts / 常用开场话术

- **S0 空白起步**：“用 `academic-writing-twin`，我准备写一篇关于 XX 的研究报告，带我一步步定选题、搭框架。”
- **S1 提纲共创**：“用 `academic-writing-twin`，这是我的提纲和实验结果，按我的风格分章写稿并排版。”
- **S2 已有初稿去 AI 味**：“用 `academic-writing-twin`，锁死核心方法与数据不变，诊断这份初稿的 AI 味并按我的风格重构排版。”
- **S3 终稿排版质检**：“用 `academic-writing-twin`，正文文字不动，帮我转成学术三线表 Word/PDF/LaTeX 并跑全套审计。”
- **S4 训练或新建分身**：“用 `academic-writing-twin`，新建一个 `journal-en` 英文期刊分身，继承 Core 思维方式但覆盖允许参考文献带 DOI。”
- **S5 透明查账与回滚**：“用 `academic-writing-twin`，展示我全部分身以及合并后的生效规则来源 / 把上一条错误记忆回滚。”

---

## CLI Cheat Sheet / 常用脚本命令

```bash
# Inspect Core + all Layer 2 Personas
python scripts/twin_manager.py list

# Show merged effective rules with provenance ([LOCKED Core] / [Inherited Core] / [Persona Override])
python scripts/twin_manager.py status --persona <persona_id>

# Create, clone, promote, lock/unlock, snapshot, rollback, or reset to L0
python scripts/twin_manager.py create --persona journal-en --desc "English journal twin" --lang en
python scripts/twin_manager.py clone --from course-cn --to thesis-cn
python scripts/twin_manager.py promote --persona journal-en --rule <RULE_KEY> [--lock]
python scripts/twin_manager.py lock --rule D4_NO_AI_DISCLOSURE_SECTION
python scripts/twin_manager.py validate --all
python scripts/twin_manager.py rollback --id <snapshot_id>
python scripts/twin_manager.py reset-l0 --yes

# Run layered rule-driven audit on Markdown / DOCX / LaTeX
python scripts/audit_paper.py --md paper.md --docx paper.docx --persona <persona_id>
```

---

## License

Released under the [MIT License](./LICENSE).
