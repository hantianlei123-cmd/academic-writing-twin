#!/usr/bin/env python3
"""
Self-contained End-to-End Test Suite for `academic-writing-twin`.
Tests L0 initialization, multi-persona creation/cloning/override, [LOCKED] Core redline
enforcement, bilingual DOCX/LaTeX builds, format/voice extraction, scanned PDF fallback,
snapshot/rollback, and reset-l0 inside an isolated temporary directory.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz  # PyMuPDF

REPO_ROOT = Path(__file__).resolve().parents[1]


def run(cmd, expect_ok=True):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if expect_ok and p.returncode != 0:
        raise AssertionError(
            f"Command failed (rc={p.returncode}): {' '.join(map(str, cmd))}\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}"
        )
    if not expect_ok and p.returncode == 0:
        raise AssertionError(
            f"Command unexpectedly succeeded: {' '.join(map(str, cmd))}\nSTDOUT:\n{p.stdout}"
        )
    return p


def make_scanned_pdf(path: Path):
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 200, 200), False)
    pix.clear_with(240)
    page.insert_image(fitz.Rect(50, 50, 500, 750), pixmap=pix)
    doc.save(path)
    doc.close()


def main():
    with tempfile.TemporaryDirectory(prefix="awt_pub_e2e_") as tmp_str:
        tmp = Path(tmp_str)
        skill = tmp / "academic-writing-twin"
        shutil.copytree(REPO_ROOT, skill, ignore=shutil.ignore_patterns(".git", "__pycache__", ".snapshots"))
        sc = skill / "scripts"

        # 1. Verify clean L0 cold-start state passes list / status / validate
        print("[TEST 1] L0 cold-start validation & persona creation")
        run([sys.executable, sc / "twin_manager.py", "list"])
        run([sys.executable, sc / "twin_manager.py", "status"])
        run([sys.executable, sc / "twin_manager.py", "validate", "--all"])

        # Configure sample Core rules (including 1 [LOCKED] hard redline) inside temp sandbox
        core_rules = skill / "references/memory/core/active_rules.md"
        core_rules.write_text("""# Global Active Rules (Test Sandbox)

- `A1_NO_HEADING_UNDERLINES`: **ON** — Zero heading underlines.
- `A2_THREE_LINE_TABLES`: **ON** — Plain academic three-line tables.
- `A3_MAX_YU_HEADING_RATIO`: **0.20** — Max 20% paired headings.
- `B1_NO_CN_EN_PARENS`: **ON** — Prohibit CN(EN) glosses.
- `B2_STRICT_EM_DASH_QUOTES`: **ON** — Strict em-dash and quote restraint.
- `B3_ANTI_CLICHE`: **ON** — Ban AI clichés.
- `C1_COMPLETE_PARAGRAPHS`: **ON** — Cohesive multi-sentence paragraphs.
- `C2_NO_BULLET_PROSE`: **ON** — No bullet prose in main body.
- `D1_SUPERSCRIPT_CITATIONS_1TO1`: **ON** — 1-to-1 superscript citations.
- `D2_UNIFORM_REFS_NO_DOI_URL`: **ON** — Strip DOIs/URLs by default.
- `D4_NO_AI_DISCLOSURE_SECTION`: **ON** [LOCKED] — Global hard redline.
""", encoding="utf-8")

        run([sys.executable, sc / "twin_manager.py", "create", "--persona", "course-cn", "--name", "中文课程分身", "--desc", "Chinese course reports", "--lang", "zh"])
        run([sys.executable, sc / "twin_manager.py", "create", "--persona", "journal-en", "--name", "English Journal", "--desc", "English journal papers with DOIs", "--lang", "en"])
        j_ovr = skill / "references/memory/personas/journal-en/rules_override.md"
        j_ovr.write_text("""# Overrides (`journal-en`)
- `D2_UNIFORM_REFS_NO_DOI_URL`: **OFF** — English journals require DOIs.
- `B1_NO_CN_EN_PARENS`: **OFF** — Allow acronyms.
- `A3_MAX_YU_HEADING_RATIO`: **0.35** — Test rule for promote.
""", encoding="utf-8")
        run([sys.executable, sc / "twin_manager.py", "validate", "--all"])
        p_st = run([sys.executable, sc / "twin_manager.py", "status", "--persona", "journal-en"])
        assert "Persona Override (journal-en; Core was ON)" in p_st.stdout
        assert "[LOCKED Core]" in p_st.stdout
        print("  [PASS] L0 bootstrap, multi-persona creation, and merged dashboard attribution verified")

        # 2. Chinese DOCX + LaTeX build, format round-trip, scanned PDF guard, and audit
        print("[TEST 2] Chinese DOCX + LaTeX build, extract_format, voice stats & audit")
        cn_md = tmp / "sample_cn.md"
        cn_md.write_text("""---
title: 城市交通流量时序数据预处理实证研究
author: 示例作者
student_id: 20260001
date: 2026年12月
---

# 摘要

城市道路逐小时交通流量数据受检测器故障与通信延迟影响，普遍存在离散空缺与局部异常。在此基础上，本文以主干道全年监测记录为对象，比较多种填补方案在离线历史修复口径下的表现。研究发现，短时断测适合采用时间线性插值，而跨时段连续缺失结合邻近断面同步观测更为稳健。

**关键词**：交通流量；数据预处理；缺失填补；稳健性检验

# 第一章 引言

城市交通治理高度依赖高质量微观监测数据，但现实采集链路难以避免偶发丢包与设备检修带来的空白记录。现有文献多聚焦单一随机缺失假设[1]，对连续长时段断测及高峰极值保护仍缺乏系统评估[2]。

## 1.1 研究边界说明

本文聚焦离线历史数据修复任务，不涉及实时在线滚动预测，也不改变原始监测记录的真实极值分布。为了系统评估不同插补策略的表现，我们在相同窗口内构造人工遮盖实验，表 1.1 汇总了核心误差指标。

表 1.1 不同填补方法在两类缺失情景下的误差对比

| 填补方法 | 随机缺失误差 | 连续缺失误差 |
| :--- | :---: | :---: |
| 历史中位数 | 24.30 | 25.10 |
| 时间线性插值 | 8.15 | 29.40 |
| 组合修复方案 | 8.15 | 14.20 |

从表 1.1 可以看到，组合修复方案兼顾了短时平滑性与长时跨断面稳健性，其误差公式可写为 $e_i = |y_i - \\hat{y}_i|$。相比单一历史中位数方案，该方法在随机缺失场景下大幅降低误差，并在连续断测场景下避免漂移失真。

# 参考文献

[1] 张三. 城市交通流数据质量控制方法研究[J]. 交通运输系统工程与信息, 2023, 23(2): 45-53.
[2] 李四, 王五. 复杂缺失模式下的时空插补实证分析[J]. 统计研究, 2024, 41(4): 88-99.
""", encoding="utf-8")
        out_docx = tmp / "sample_cn.docx"
        out_tex = tmp / "sample_cn.tex"
        run([sys.executable, sc / "build_docx.py", "--md", cn_md, "--docx", out_docx])
        run([sys.executable, sc / "build_latex.py", "--md", cn_md, "--tex", out_tex])
        run([sys.executable, sc / "audit_paper.py", "--md", cn_md, "--docx", out_docx, "--tex", out_tex, "--persona", "course-cn"])

        ef = json.loads(run([sys.executable, sc / "extract_format.py", "--input", out_docx]).stdout)
        assert ef["cn_font"] == "宋体" and abs(ef["line_spacing"] - 1.5) < 0.05
        vs = json.loads(run([sys.executable, sc / "extract_voice_stats.py", "--input", cn_md]).stdout)
        assert vs["dominant_language"] == "zh"

        scanned = tmp / "scanned.pdf"
        make_scanned_pdf(scanned)
        assert json.loads(run([sys.executable, sc / "extract_format.py", "--input", scanned]).stdout).get("is_scanned_pdf") is True
        print("  [PASS] CN DOCX/LaTeX/audit/extract_format/voice_stats & scanned PDF guard passed")

        # 3. English paper DOI override vs course-cn rejection + [LOCKED] redline attack
        print("[TEST 3] Per-persona override behavior & [LOCKED] redline attack enforcement")
        en_md = tmp / "sample_en.md"
        en_md.write_text("""# Abstract

Urban sensing networks routinely experience intermittent hardware outages that distort longitudinal summaries. This study evaluates transparent imputation baselines across isolated and contiguous outage regimes. Results indicate that combining short-gap temporal interpolation with cross-station medians improves reconstruction accuracy consistently.

**Keywords**: Data Preprocessing; Imputation; Time Series

# 1 Introduction

Reliable monitoring underpins operational decision-making across environmental and mobility domains. Physical sensors encounter communication drops and calibration windows that produce both isolated gaps and multi-day outages[1]. Naive deletion or static median replacement distorts heavy-tail peaks and degrades downstream statistical models[2].

# References

[1] Zhang S. Quality control in urban sensing[J]. Environmental Data Science, 2023, 12(2): 45-58. https://doi.org/10.1000/eds.2023.01
[2] Li W, Chen H. Spatio-temporal imputation under contiguous outages[J]. Journal of Applied Statistics, 2024, 51(4): 210-226. https://doi.org/10.1000/jas.2024.09
""", encoding="utf-8")
        run([sys.executable, sc / "audit_paper.py", "--md", en_md, "--persona", "journal-en"])
        p_cn_fail = run([sys.executable, sc / "audit_paper.py", "--md", en_md, "--persona", "course-cn"], expect_ok=False)
        assert "D2_REFS_UNIFORM_NO_DOI_URL" in p_cn_fail.stdout

        # Attempt rogue override of [LOCKED] Core rule
        j_ovr.write_text(j_ovr.read_text(encoding="utf-8") + "\n- `D4_NO_AI_DISCLOSURE_SECTION`: **OFF**\n", encoding="utf-8")
        p_vl = run([sys.executable, sc / "twin_manager.py", "validate", "--all"], expect_ok=False)
        assert "LOCKED Core redline violation" in p_vl.stdout
        en_ai = tmp / "en_ai.md"
        en_ai.write_text(en_md.read_text(encoding="utf-8").replace("# References", "## 1.1 AI Tool Usage Disclosure\n\nDrafted with AI.\n\n# References"), encoding="utf-8")
        p_al = run([sys.executable, sc / "audit_paper.py", "--md", en_ai, "--persona", "journal-en"], expect_ok=False)
        assert "LOCKED_CORE_REDLINE_CONFLICT" in p_al.stdout and "D4_NO_AI_DISCLOSURE_SECTION" in p_al.stdout
        print("  [PASS] Persona override + [LOCKED] redline attack rejection verified")

        # 4. Promote, lock/unlock, clone, delete, snapshot/rollback, reset-l0
        print("[TEST 4] promote / lock / unlock / clone / delete / rollback / reset-l0")
        j_ovr.write_text("\n".join(l for l in j_ovr.read_text(encoding="utf-8").splitlines() if "D4_NO_AI_DISCLOSURE_SECTION" not in l) + "\n", encoding="utf-8")
        p_sn = run([sys.executable, sc / "twin_manager.py", "snapshot", "--label", "checkpoint"])
        snap_id = [tok for tok in p_sn.stdout.split() if tok.endswith("_checkpoint")][0]

        run([sys.executable, sc / "twin_manager.py", "promote", "--persona", "journal-en", "--rule", "A3_MAX_YU_HEADING_RATIO"])
        run([sys.executable, sc / "twin_manager.py", "lock", "--rule", "A1_NO_HEADING_UNDERLINES"])
        run([sys.executable, sc / "twin_manager.py", "unlock", "--rule", "A1_NO_HEADING_UNDERLINES"])
        run([sys.executable, sc / "twin_manager.py", "clone", "--from", "course-cn", "--to", "thesis-cn"])
        run([sys.executable, sc / "twin_manager.py", "delete", "--persona", "thesis-cn"], expect_ok=False)
        run([sys.executable, sc / "twin_manager.py", "delete", "--persona", "thesis-cn", "--yes"])
        run([sys.executable, sc / "twin_manager.py", "rollback", "--id", snap_id])
        run([sys.executable, sc / "twin_manager.py", "reset-l0"], expect_ok=False)
        run([sys.executable, sc / "twin_manager.py", "reset-l0", "--yes"])
        run([sys.executable, sc / "twin_manager.py", "validate", "--all"])
        print("  [PASS] Full memory lifecycle verified cleanly")

        # 5. Pure English DOCX + LaTeX + Voice Stats
        print("[TEST 5] Pure English DOCX + LaTeX + Voice Stats")
        run([sys.executable, sc / "build_docx.py", "--md", en_md, "--docx", tmp / "en.docx"])
        run([sys.executable, sc / "build_latex.py", "--md", en_md, "--tex", tmp / "en.tex"])
        en_vs = json.loads(run([sys.executable, sc / "extract_voice_stats.py", "--input", en_md]).stdout)
        assert en_vs["dominant_language"] == "en"
        print("  [PASS] Pure English pipeline verified")

    print("\n==========================================")
    print("ALL 5 PUBLIC REPO E2E TESTS PASSED 100%!")
    print("==========================================")


if __name__ == "__main__":
    main()
