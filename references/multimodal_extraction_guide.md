# Multimodal Style, Thinking & Register Extraction Guide

How to distill rich, multi-dimensional user signals from chats, audio recordings, reference papers, and revision feedback—without ever dumping whole articles into memory.

> **Mandatory Consent Gate**: Never perform extraction or save extracted specs silently. First ask the user *whether* they want to extract from the uploaded file/audio and *which* dimensions to extract; after extracting, present a layer-labeled preview card and write to `references/memory/` **only after explicit user confirmation**.

## 1. Extract Across Orthogonal Dimensions & Route to the Right Memory Layer

| Dimension | Target Layer & File | Signals to Distill | What NOT to Store |
| :--- | :--- | :--- | :--- |
| **Core Voice & Rhythm** | `Layer 1` → `core/style_dna.md` | Paragraph length range, sentence pacing, authentic connectors, 3-step chart-reading cadence, quarantined flaws | Full paragraphs or verbatim templates |
| **Core Thinking & Argument** | `Layer 1` → `core/thinking_and_argument.md` | How research problems are framed, literature critique sharpness, stance on negative/counter-intuitive findings, empirical vs. theoretical weight | Topic-specific facts from one old paper |
| **Global Rules & Hard Redlines** | `Layer 1` → `core/active_rules.md` | User-confirmed baseline rules from `anti_ai_playbook.md` + optional `[LOCKED]` global redlines | Unconfirmed rules imposed without asking |
| **Persona Register & Deltas** | `Layer 2` → `personas/<id>/style_delta.md` & `rules_override.md` | How a specific track (course report / thesis / EN journal / internship report) shifts tone, density, or overrides non-locked Core rules | Duplicating Core rules unchanged; one-off deadlines |
| **Persona Format Grammar** | `Layer 2` → `personas/<id>/format_specs/` | Heading hierarchy, typography JSON, target page budget, table/figure captions, appendix style | Hardcoded cover metadata from a single past thesis |

## 2. Distilling from Different Input Modalities

- **Reference Papers (PDF / Word / Markdown)**:
  - **Ask before running scripts**: Once confirmed, run `python scripts/extract_format.py --input <file>` for exact typography/spacing (gracefully detects scanned PDFs without guessing!) and `python scripts/extract_voice_stats.py --input <file>` for quantitative stylometric metrics (paragraph length mean/std, sentence burstiness, punctuation per 1k chars, real transition connectors, self-reference framing).
  - Store at most **2–3 one-sentence user-approved micro-anchors** (never whole paragraphs or articles) so voice stays authentic without rigid overfitting.
  - Explicitly separate *authentic positive voice* from *old student typos/formatting mistakes* (quarantine errors, never mimic them).
- **Audio Recordings (Advisor Feedback, Lectures, Voice Memos)**:
  - Split every extracted insight into:
    1. **Reusable Playbook / Profile Candidates** (e.g., general anti-AI rules, citation rigor, figure standards) — presented to the user for opt-in confirmation;
    2. **Single-Task Rubric Items** (e.g., specific required models, AI reflection section, appendix screenshots) — kept strictly in the current task brief.
- **Live Dialogue & Revision Critiques (Highest-Value Growth Signal!)**:
  - Every time the user corrects a wording, rejects a heading pattern (e.g., `XX与XX`), or praises a specific analytical angle (e.g., honestly reporting a counter-intuitive log-retransformation trade-off), treat it as a high-precision signal.
  - Check whether it contradicts an older note in `core/style_dna.md` or `personas/<id>/style_delta.md`—if so, record a **Preference Drift Observation** in `core/twin_meta.md` and confirm updating the baseline or branching a new persona when a pattern repeats.
