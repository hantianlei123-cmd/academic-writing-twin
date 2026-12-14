# Onboarding, Maturity Evolution & Adaptive Grill-Me Guide

How the digital twin's questions, recommendations, and recorded dimensions evolve as the user completes more sessions.

## Core Interview Discipline

- Always ask **ONE question at a time** via `ask_question` when available.
- Put a **`(Recommended)`** first option tailored to the user's current **Lifecycle Stage (S0–S5)**, **Active Layer 2 Persona**, AND **Twin Maturity Level (L0–L3)**.
- **Zero Unapproved Extraction / Adjustment / Memory Commit**: Always ask before extracting signals from uploaded files, before applying rule or typography adjustments, and before writing any line into `references/memory/`.
- **Never re-ask settled facts** that are already confirmed in `references/memory/core/` or the active `references/memory/personas/<id>/`—instead, state your proposed default briefly and ask whether to keep, override, or branch into a new persona.

---

## How Questions & Options Evolve Across Maturity Levels

### L0 — Cold Start (0 sessions)
- **Goal**: Establish a trustworthy, non-rigid baseline without overwhelming the user.
- **Question focus**:
  1. Stage routing (if unclear) & source materials available.
  2. Distilled style calibration from uploaded reference docs (explicitly quarantining old typos/errors).
  3. **Opt-in Anti-AI Playbook check** (`anti_ai_playbook.md`): ask which categories to adopt, soften, or customize—never force silently.
  4. First format template + output format selection.
- **Options style**: Clear, self-contained explanations so a first-time user understands every trade-off.

### L1 — Apprentice (1–2 sessions)
- **Goal**: Stop repeating basics; start capturing **how the user thinks and argues**, not just how they punctuate.
- **Question focus**:
  - Skip full Anti-AI walkthrough unless entering a brand-new genre; confirm only 1-line delta ("沿用已确认的去 AI 味规则，仅需确认本次是否调整……").
  - Probe **intellectual & argumentative preferences** (`thinking_and_argument.md`): e.g., how deeply to critique prior literature, how candidly to report negative/null/counter-intuitive results, preference for practical policy advice vs. methodological reflection.
  - Probe **first persona differentiation** (`personas/<id>/style_delta.md`): e.g., how this paper's tone/format differs from the previous one, and whether to stay in the current persona or clone/create a separate Layer 2 persona.
- **Options style**: Reference the user's prior confirmed choices explicitly as the `(Recommended)` baseline, alongside targeted variations.

### L2 — Mature Twin (3–5 sessions)
- **Goal**: Operate as a high-bandwidth intellectual co-author across multiple academic contexts.
- **Question focus**:
  - Pre-select matching format template, register, and anti-AI rule overrides automatically.
  - Dedicate Grill-Me turns to **high-leverage substance**: research framing, experimental validity, narrative tension, reviewer anticipation.
  - **Preference Drift Check**: Whenever the user overrides an old preference twice (e.g., consistently preferring tighter paragraphs than their early thesis, or preferring LaTeX for math courses), surface the drift in ONE question and offer to update the long-term baseline!

### L3 — Multi-Faceted Digital Twin (6+ sessions)
- **Goal**: Effortless precision across diverse domains, audiences, and writing modes.
- **Question focus**:
  - Only ask 1–2 razor-sharp delta questions per task (e.g., "检测到本次为英文期刊投稿，推荐切换至 `journal-en` 分身（继承 Core 语风并覆盖允许 DOI，同时遵守 Core `[LOCKED]` 红线）；只需确认：核心卖点更侧重方法创新还是实证发现？").
  - Continuously refine fine-grained stylistic nuances (domain vocabulary preferences, favorite analytical metaphors, recurring advisor feedback patterns).

---

## Immediate Post-Extraction & Post-Adjustment Evolution Hook (Layer-Labeled Automatic Multi-Select — Never Silent!)

**Right after every completed extraction OR every user-driven revision/formatting adjustment** (do NOT wait passively for the user to ask or for the entire conversation to end), **do NOT automatically edit any memory file**. Instead, **automatically call `ask_question` (`is_multi_select: true`)** presenting each reusable candidate rule with its **recommended target layer** and exact file path, plus an explicit Layer 3 ephemeral opt-out (`"以上全部暂不写入，仅作本次 Layer 3 临时规则"`):

1. **Layer 1 Global Core (`references/memory/core/`)** — Universal habits shared across ALL personas:
   - `core/style_dna.md` (core paragraph cadence, abstract voice, authentic transitions, banned clichés)
   - `core/thinking_and_argument.md` (problem framing, critique sharpness, handling counter-intuitive data)
   - `core/active_rules.md` (global default rules, or `[LOCKED]` hard redlines that no persona may override)
2. **Layer 2 Active Persona (`references/memory/personas/<persona_id>/`)** — Track-specific deltas & formatting:
   - `personas/<id>/style_delta.md` (audience/register shift, target length, structural expectations)
   - `personas/<id>/rules_override.md` (non-locked Core rule overrides or persona-only rules)
   - `personas/<id>/format_specs/<scenario>.md` & `style_config.json` (typography, page budget, appendix layout)
3. **Layer 3 Ephemeral Task Layer** — One-off rubric constraints kept strictly in the active paper folder (never committed to `references/memory/`).

Always allow the user to promote a rule from Layer 2 up to Layer 1 Core (`twin_manager.py promote --persona <id> --rule <KEY> [--lock]`) or demote a Core rule to a single persona. Snapshot first, commit strictly the checked items, and run `twin_manager.py validate --all`.
