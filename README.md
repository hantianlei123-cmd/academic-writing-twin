# `academic-writing-twin`

**三层分层记忆 · 多分身协同 · 全生命周期学术论文与研究报告写作数字分身 Skill**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Agent Skill](https://img.shields.io/badge/Spec-SKILL.md-green.svg)](./SKILL.md)
[![Edition](https://img.shields.io/badge/Edition-L0%20Clean%20Cold%20Start-brightgreen.svg)](#)

> 兼容 **Google Antigravity**、**Claude Code**、**Cursor**、**Codex** 以及所有支持标准 `SKILL.md` 规范的 AI Agent 工具。  
> 本仓库为 **L0 纯净空白冷启动版**（空 `core/` + 空 `personas/`），不含任何预置个人记忆或隐私数据，安装即可从零培养属于你的多层学术写作分身。

---

## 核心亮点

市面上大多数写作类 Skill 只依赖单个扁平的 `VOICE.md` 与纯 Prompt 提示词，模型一旦写长文就容易“忘规则、串风格”。`academic-writing-twin` 将**三层分层记忆治理**与 **6 个可执行的 Python 构建及质检脚本**打通为完整闭环：

1. **三层继承覆盖 + `[LOCKED]` 硬红线保护**
   - **Layer 1 全局底层人格（`references/memory/core/`）**：沉淀你通用的行文语风、论证习惯与全局规则，只录入一次，所有分身默认继承。支持给底线规则打上 `[LOCKED]` 标记，**任何 Layer 2 分身均不可覆盖**（由 `twin_manager.py validate` 与 `audit_paper.py` 在代码层面强制拦截）。
   - **Layer 2 独立分身层（`references/memory/personas/<id>/`）**：写中文课程报告、学位论文、英文期刊或实习研究报告时，可按需新建或克隆独立分身（如 `course-report`、`thesis-cn`、`journal-en`），每个分身**只保存相对 Core 的差异**、非锁定规则覆盖与专属排版规范。
   - **Layer 3 单篇任务临时层**：单次作业或审稿人的临时要求仅保留在当前论文目录内，写完即止，绝不污染长期分身记忆。

2. **三条显式确认硬闸门 + 全透明查账回滚**
   - **未经确认不擅自提取**：绝不悄悄解析你上传的参考论文或录音。
   - **未经确认不擅自调整**：绝不私自改字体行距、开关去 AI 味规则或增删章节。
   - **每次提取或调整后自动按层多选固化**：自动弹出多选确认卡，为每条候选记忆明码标注推荐归属层（`[→ Layer 1 Core]`、`[→ Layer 1 Core [LOCKED]]`、`[→ Layer 2 当前分身]` 或仅作本次 Layer 3 临时有效）；每次写入前自动创建 Snapshot，支持随时一键 `rollback` 回滚或 `reset-l0` 重置。

3. **6 个 Python 脚本驱动真闭环（不止是 Prompt）**
   - `twin_manager.py`：多分身与三层记忆 CLI 管家（`list` / `status` / `create` / `clone` / `delete` / `promote` / `lock` / `unlock` / `validate` / `snapshot` / `rollback` / `reset-l0`），查账时逐条标注规则来源（`[LOCKED Core]`、`[Inherited Core]`、`[Persona Override]`、`[Persona Only]`）。
   - `audit_paper.py`：自动合并 Layer 1 Core 与 Layer 2 Persona 规则，对 `.md`、`.docx`（深入 XML 核验标题下横线、三线表边框与底纹、上标 `[n]` 引用、零 raw LaTeX 泄漏）及 `.tex` 执行中英双语质检，并强制拦截 `[LOCKED]` 红线冲突。
   - `extract_format.py` 与 `extract_voice_stats.py`：从 `.docx` / `.pdf` / `.md` 精确提取排版 JSON（自动识别扫描版 PDF 并安全降级）以及量化文风指纹（段长/句长突发度、标点密度、高频连接词），绝不将全文原文塞进记忆。
   - `build_docx.py` 与 `build_latex.py`：按样式 JSON 生成规范学术 Word/PDF（纯三线表、数学公式渲染、上标引用、自动更新 TOC 目录）或 XeLaTeX 源码（`ctexart` + `booktabs`）。

4. **任意节点直入（`S0`–`S5`）+ 成熟度自适应（`L0`–`L3`）**
   - 支持从 `S0`（空白选题）、`S1`（提纲共创）、`S2`（初稿改写去 AI 味）、`S3`（终稿排版质检）、`S4`（纯训练或新建分身）、`S5`（透明查账与回滚）任意阶段直接切入；即使是 `L0` 首次使用也不强制走完冗长建档问卷，采用 Grill-Me 单题推进，只补问当前任务真正缺少的前提条件，且越用提问越精简。

---

## 目录架构

```text
academic-writing-twin/
├── SKILL.md                                  # 总控协议：三层记忆、S0–S5 节点路由、三条显式确认硬闸门
├── README.md                                 # 使用文档与安装指南
├── LICENSE                                   # MIT 开源协议
├── requirements.txt                          # Python 依赖清单
├── references/
│   ├── lifecycle_playbooks.md                # S0–S5 全生命周期剧本（任意节点直入）
│   ├── onboarding_grill_tree.md              # L0–L3 动态 Grill-Me 决策树与按层标注多选固化钩子
│   ├── multimodal_extraction_guide.md        # 多模态（文档/录音/对话）特征蒸馏规范（不存全文）
│   ├── anti_ai_playbook.md                   # A–D 四维可选去 AI 味与学术规范规则库
│   ├── output_formats.md                     # Word+PDF+MD / 纯 Word / 纯 Markdown / LaTeX 导出管线
│   └── memory/
│       ├── _templates/                       # 空白模板（core_blank/ 与 persona_blank/）
│       ├── core/                             # Layer 1 全局 Core（克隆后为 L0 空白状态）
│       └── personas/                         # Layer 2 独立分身目录（克隆后为空）
├── scripts/
│   ├── twin_manager.py                       # 三层记忆与多分身 CLI 管家（强制校验 [LOCKED] 红线）
│   ├── audit_paper.py                        # 规则驱动的中英双语 MD / DOCX / LaTeX 审计器
│   ├── extract_format.py                     # 排版参数提取器（.docx / .pdf，含扫描版 PDF 检测）
│   ├── extract_voice_stats.py                # 中英文定量文风指纹测算器
│   ├── build_docx.py                         # 样式 JSON 驱动的学术 Word/PDF 生成器
│   └── build_latex.py                        # XeLaTeX 生成器（ctexart + booktabs 三线表）
└── tests/
    └── test_e2e.py                           # 自包含端到端自动化测试套件（5 组测试，临时沙盒运行）
```

---

## 快速开始

### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

> **跨平台 PDF 导出说明**：
> - **Windows**：可选安装 `pywin32`，配合 `build_docx.py --pdf-only` 自动调用本机 Word COM 刷新目录页码并导出 PDF。
> - **macOS / Linux**：可使用 LibreOffice 命令行将 `.docx` 转为 PDF（`soffice --headless --convert-to pdf <file.docx>`）。

### 2. 安装到你的 AI Agent 工具

直接将本仓库克隆到对应工具的全局 Skills 目录即可生效：

```bash
# Google Antigravity (macOS / Linux)
git clone https://github.com/hantianlei123-cmd/academic-writing-twin.git ~/.gemini/config/skills/academic-writing-twin

# Google Antigravity (Windows PowerShell)
git clone https://github.com/hantianlei123-cmd/academic-writing-twin.git "$HOME\.gemini\config\skills\academic-writing-twin"

# Claude Code
git clone https://github.com/hantianlei123-cmd/academic-writing-twin.git ~/.claude/skills/academic-writing-twin
```

### 3. 运行自动化自检

```bash
python tests/test_e2e.py
python scripts/twin_manager.py list
python scripts/twin_manager.py validate --all
```

---

## 日常常用开场话术

- **S0 空白起步**：“用 `academic-writing-twin`，我准备写一篇关于 XX 的研究报告，带我一步步定选题、搭框架。”
- **S1 提纲共创**：“用 `academic-writing-twin`，这是我的提纲和实验结果，按我的风格分章写稿并排版。”
- **S2 已有初稿去 AI 味**：“用 `academic-writing-twin`，锁死核心方法与数据不变，诊断这份初稿的 AI 味并按我的风格重构排版。”
- **S3 终稿排版质检**：“用 `academic-writing-twin`，正文文字不动，帮我转成学术三线表 Word/PDF/LaTeX 并跑全套审计。”
- **S4 训练或新建分身**：“用 `academic-writing-twin`，新建一个 `journal-en` 英文期刊分身，继承 Core 思维方式但覆盖允许参考文献带 DOI。”
- **S5 透明查账与回滚**：“用 `academic-writing-twin`，展示我全部分身以及合并后的生效规则来源 / 把上一条错误记忆回滚。”

---

## 常用 CLI 脚本命令速查

```bash
# 查看 Layer 1 Core 与所有 Layer 2 分身概览
python scripts/twin_manager.py list

# 查看指定分身合并后的生效记忆与规则来源（[LOCKED Core] / [Inherited Core] / [Persona Override]）
python scripts/twin_manager.py status --persona <persona_id>

# 新建、克隆、提权至全局 Core、锁定/解锁硬红线、校验、回滚或一键重置 L0
python scripts/twin_manager.py create --persona journal-en --desc "英文期刊分身" --lang en
python scripts/twin_manager.py clone --from course-cn --to thesis-cn
python scripts/twin_manager.py promote --persona journal-en --rule <RULE_KEY> [--lock]
python scripts/twin_manager.py lock --rule D4_NO_AI_DISCLOSURE_SECTION
python scripts/twin_manager.py validate --all
python scripts/twin_manager.py rollback --id <snapshot_id>
python scripts/twin_manager.py reset-l0 --yes

# 对 Markdown / DOCX / LaTeX 运行三层合并规则审计
python scripts/audit_paper.py --md paper.md --docx paper.docx --persona <persona_id>
```

---

## License

本项目基于 [MIT License](./LICENSE) 开源。
