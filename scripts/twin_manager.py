#!/usr/bin/env python3
"""
Three-Layer Hierarchical Digital Twin Memory Manager for `academic-writing-twin`.

Architecture:
  Layer 1 (Global Core)        : references/memory/core/
  Layer 2 (Independent Personas): references/memory/personas/<persona_id>/
  Layer 3 (Ephemeral Task)     : Kept strictly in the active paper folder (not persisted here)

Precedence: Layer 3 (Task) > Layer 2 (Persona) > Layer 1 (Core),
EXCEPT rules marked `[LOCKED]` in Layer 1 Core, which NO Layer 2 Persona may override.

Commands:
  list                                                     List Core + all Layer 2 Personas
  status   [--persona ID]                                  Transparent dashboard (Core, or merged Core + Persona view)
  validate [--persona ID | --all]                          Validate schema, <=120-line budget, JSON, and [LOCKED] redlines
  create   --persona ID --desc "..." [--name "..."] [--lang zh]   Create a new blank Layer 2 Persona
  clone    --from SRC --to DST [--desc "..."] [--name "..."]      Clone an existing Layer 2 Persona
  delete   --persona ID --yes                              Snapshot & delete a Layer 2 Persona
  promote  --persona ID --rule KEY [--lock]                Promote a rule from Persona up to Layer 1 Core
  lock     --rule KEY                                      Mark an existing Core rule as [LOCKED] hard redline
  unlock   --rule KEY                                      Remove [LOCKED] from an existing Core rule
  snapshot [--label TAG]                                   Snapshot entire memory (Core + all Personas)
  rollback --id SNAP_ID                                    Restore Core + all Personas from a snapshot
  reset-l0 --yes                                           Snapshot & reset Core to L0 blank + clear all Personas
"""

import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SKILL_ROOT = Path(__file__).resolve().parents[1]
MEMORY_DIR = SKILL_ROOT / "references" / "memory"
CORE_DIR = MEMORY_DIR / "core"
PERSONAS_DIR = MEMORY_DIR / "personas"
TEMPLATES_DIR = MEMORY_DIR / "_templates"
SNAPSHOTS_DIR = MEMORY_DIR / ".snapshots"

MAX_FILE_LINES = 120
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
RULE_LINE_RE = re.compile(
    r"^(\s*-\s*`([A-Z]\d+_[A-Z0-9_]+)`:\s*\*\*([^*]+)\*\*)(?:\s*(\[LOCKED\]))?(.*)$"
)

CORE_REQUIRED_FILES = [
    "twin_meta.md",
    "style_dna.md",
    "thinking_and_argument.md",
    "active_rules.md",
    "evolution_log.md",
]

PERSONA_REQUIRED_FILES = [
    "persona_meta.md",
    "style_delta.md",
    "rules_override.md",
    "evolution_log.md",
]


def parse_rule_value(raw_val: str) -> Any:
    up = raw_val.strip().upper()
    if up in ("ON", "TRUE", "YES"):
        return True
    if up in ("OFF", "FALSE", "NO", "WAIVED", "SKIP"):
        return False
    try:
        return float(raw_val.strip())
    except ValueError:
        return raw_val.strip()


def parse_rules_file(path: Path) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """Return ({key: {raw, value, locked, desc, line}}, [duplicate_conflict_errors])."""
    rules: Dict[str, Dict[str, Any]] = {}
    conflicts: List[str] = []
    if not path.exists():
        return rules, conflicts
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        m = RULE_LINE_RE.match(line)
        if not m:
            continue
        key = m.group(2)
        raw_val = m.group(3).strip()
        locked = bool(m.group(4))
        desc = m.group(5).strip()
        val = parse_rule_value(raw_val)
        if key in rules and (rules[key]["value"] != val or rules[key]["locked"] != locked):
            conflicts.append(
                f"{path.name}:{idx} conflicting duplicate rule {key}: "
                f"{rules[key]['raw']}{'[LOCKED]' if rules[key]['locked'] else ''} vs "
                f"{raw_val}{'[LOCKED]' if locked else ''}"
            )
        rules[key] = {
            "raw": raw_val,
            "value": val,
            "locked": locked,
            "desc": desc,
            "line": line,
        }
    return rules, conflicts


def merge_rules(
    core_rules_path: Path, persona_rules_path: Optional[Path] = None, persona_id: str = ""
) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """
    Merge Layer 1 Core rules with optional Layer 2 Persona overrides.
    Enforces [LOCKED] hard redlines: any persona override conflicting with a [LOCKED] Core rule
    is recorded as a fatal error and the [LOCKED] Core value remains enforced.
    """
    core_rules, errors = parse_rules_file(core_rules_path)
    merged: Dict[str, Dict[str, Any]] = {}
    for k, info in core_rules.items():
        merged[k] = {
            **info,
            "source": "LOCKED Core" if info["locked"] else "Inherited Core",
        }

    if persona_rules_path and persona_rules_path.exists():
        p_rules, p_errors = parse_rules_file(persona_rules_path)
        errors.extend(p_errors)
        for k, p_info in p_rules.items():
            if k in core_rules:
                c_info = core_rules[k]
                if c_info["locked"]:
                    if p_info["value"] != c_info["value"]:
                        errors.append(
                            f"LOCKED Core redline violation in persona '{persona_id or persona_rules_path.parent.name}': "
                            f"cannot override [LOCKED] Core rule {k} (Core={c_info['raw']} [LOCKED], Persona={p_info['raw']})."
                        )
                    # Keep LOCKED Core value enforced regardless
                    continue
                if p_info["value"] == c_info["value"]:
                    merged[k]["source"] = f"Inherited Core (redundant in {persona_id or 'persona'})"
                else:
                    merged[k] = {
                        **p_info,
                        "locked": False,
                        "source": f"Persona Override ({persona_id or 'persona'}; Core was {c_info['raw']})",
                    }
            else:
                merged[k] = {
                    **p_info,
                    "source": f"Persona Only ({persona_id or 'persona'})",
                }
    return merged, errors


def read_meta_field(path: Path, field: str, default: str = "") -> str:
    if not path.exists():
        return default
    m = re.search(rf"`{re.escape(field)}`:\s*`([^`]*)`", path.read_text(encoding="utf-8"))
    return m.group(1).strip() if m else default


def list_persona_ids() -> List[str]:
    if not PERSONAS_DIR.exists():
        return []
    return sorted(
        p.name for p in PERSONAS_DIR.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))
    )


def cmd_list():
    maturity = read_meta_field(CORE_DIR / "twin_meta.md", "maturity_level", "L0")
    sessions = read_meta_field(CORE_DIR / "twin_meta.md", "sessions_completed", "0")
    default_p = read_meta_field(CORE_DIR / "twin_meta.md", "active_default_persona", "NONE")
    core_rules, _ = parse_rules_file(CORE_DIR / "active_rules.md")
    locked_keys = [k for k, v in core_rules.items() if v["locked"]]

    print("=== LAYER 1: GLOBAL CORE ===")
    print(f"  Location       : {CORE_DIR}")
    print(f"  Maturity       : {maturity} (sessions_completed={sessions})")
    print(f"  Default Persona: {default_p}")
    print(f"  Core Rules     : {len(core_rules)} active ({len(locked_keys)} [LOCKED]: {', '.join(locked_keys) or 'none'})")
    print()

    personas = list_persona_ids()
    print(f"=== LAYER 2: INDEPENDENT PERSONAS ({len(personas)}) ===")
    if not personas:
        print("  (none yet — clean L0 state; create one with `twin_manager.py create --persona <id> --desc \"...\"`)")
        return

    for pid in personas:
        pdir = PERSONAS_DIR / pid
        dname = read_meta_field(pdir / "persona_meta.md", "display_name", pid)
        desc = read_meta_field(pdir / "persona_meta.md", "description", "")
        lang = read_meta_field(pdir / "persona_meta.md", "language", "zh")
        psess = read_meta_field(pdir / "persona_meta.md", "sessions_completed", "0")
        p_rules, _ = parse_rules_file(pdir / "rules_override.md")
        fdir = pdir / "format_specs"
        fspecs = sorted(f.name for f in fdir.iterdir() if f.is_file()) if fdir.exists() else []
        badge = " [DEFAULT]" if pid == default_p else ""
        print(f"  - {pid}{badge} ({dname} | lang={lang} | sessions={psess} | overrides={len(p_rules)})")
        if desc:
            print(f"      desc   : {desc}")
        print(f"      formats: {', '.join(fspecs) if fspecs else '(none)'}")


def print_file_summary(fpath: Path, label: str):
    if not fpath.exists():
        print(f"[MISSING] {label}")
        return
    lines = fpath.read_text(encoding="utf-8").splitlines()
    bullets = [l.strip() for l in lines if l.strip().startswith(("- ", "* "))]
    status_match = re.search(r"Status:\s*`([^`]+)`|maturity_level`:\s*`([^`]+)`", "\n".join(lines))
    tag = next((g for g in status_match.groups() if g), "ACTIVE") if status_match else "ACTIVE"
    print(f"--- {label} ({len(lines)}/{MAX_FILE_LINES} lines | {tag}) ---")
    for b in bullets[:12]:
        print(f"  {b}")
    if len(bullets) > 12:
        print(f"  ... (+{len(bullets) - 12} more items)")
    print()


def cmd_status(persona: Optional[str]):
    if not CORE_DIR.exists():
        print(f"[ERROR] Layer 1 Core directory not found at {CORE_DIR}")
        sys.exit(1)

    if persona:
        pdir = PERSONAS_DIR / persona
        if not pdir.exists():
            print(f"[ERROR] Persona '{persona}' not found. Available: {list_persona_ids()}")
            sys.exit(1)
        print(f"=== DIGITAL TWIN MERGED TRANSPARENCY DASHBOARD (Core + Persona: {persona}) ===")
        print(f"Layer 1 Core   : {CORE_DIR}")
        print(f"Layer 2 Persona: {pdir}\n")
    else:
        print("=== DIGITAL TWIN TRANSPARENCY DASHBOARD (Layer 1 Global Core) ===")
        print(f"Layer 1 Core: {CORE_DIR}\n")

    print(">>> LAYER 1: GLOBAL CORE <<<")
    for fname in CORE_REQUIRED_FILES:
        if fname == "active_rules.md" and persona:
            continue  # Printed in merged effective rules view below
        print_file_summary(CORE_DIR / fname, f"core/{fname}")

    if persona:
        pdir = PERSONAS_DIR / persona
        print(f">>> LAYER 2: PERSONA DELTA ({persona}) <<<")
        for fname in PERSONA_REQUIRED_FILES:
            if fname == "rules_override.md":
                continue
            print_file_summary(pdir / fname, f"personas/{persona}/{fname}")

        fdir = pdir / "format_specs"
        if fdir.exists():
            print(f"--- personas/{persona}/format_specs/ ---")
            for f in sorted(fdir.iterdir()):
                if f.is_file():
                    n = len(f.read_text(encoding="utf-8").splitlines())
                    print(f"  - {f.name} ({n} lines)")
            print()

        merged, errors = merge_rules(CORE_DIR / "active_rules.md", pdir / "rules_override.md", persona)
        print(f">>> EFFECTIVE MERGED RULES (Core + {persona}) <<<")
        if not merged:
            print("  (No active rules configured yet — L0 blank state)")
        for k, info in merged.items():
            print(f"  - `{k}` = **{info['raw']}**   [{info['source']}]")
        if errors:
            print("\n[CONFLICTS DETECTED]")
            for e in errors:
                print(f"  [FAIL] {e}")
    else:
        personas = list_persona_ids()
        print(f">>> LAYER 2: AVAILABLE PERSONAS ({len(personas)}) <<<")
        if not personas:
            print("  (none yet)")
        else:
            for pid in personas:
                dname = read_meta_field(PERSONAS_DIR / pid / "persona_meta.md", "display_name", pid)
                print(f"  - {pid} ({dname})  --> inspect merged view: `twin_manager.py status --persona {pid}`")

    print("\nTip: Use `list`, `validate`, `create`, `clone`, `promote`, `lock`, `snapshot`, `rollback`, or `reset-l0`.")


def cmd_validate(persona: Optional[str], validate_all: bool) -> int:
    issues: List[str] = []
    warnings: List[str] = []

    if not CORE_DIR.exists():
        print(f"[FAIL] Layer 1 Core directory missing: {CORE_DIR}")
        return 1

    # 1. Validate Layer 1 Core
    for fname in CORE_REQUIRED_FILES:
        fp = CORE_DIR / fname
        if not fp.exists():
            issues.append(f"Missing required Core file: core/{fname}")
            continue
        lines = fp.read_text(encoding="utf-8").splitlines()
        if len(lines) > MAX_FILE_LINES:
            issues.append(f"core/{fname} has {len(lines)} lines (exceeds {MAX_FILE_LINES}-line budget)")

    _, core_rule_errors = parse_rules_file(CORE_DIR / "active_rules.md")
    issues.extend(core_rule_errors)

    # Check active_default_persona integrity
    default_p = read_meta_field(CORE_DIR / "twin_meta.md", "active_default_persona", "NONE")
    existing_personas = list_persona_ids()
    if default_p and default_p != "NONE" and default_p not in existing_personas:
        issues.append(f"core/twin_meta.md active_default_persona='{default_p}' does not exist in personas/")

    # 2. Determine which Layer 2 Personas to validate
    if persona:
        if persona not in existing_personas:
            issues.append(f"Requested persona '{persona}' does not exist in personas/")
            targets = []
        else:
            targets = [persona]
    else:
        targets = existing_personas

    for pid in targets:
        pdir = PERSONAS_DIR / pid
        if not SLUG_RE.match(pid):
            issues.append(f"Persona ID '{pid}' violates slug format ^[a-z0-9][a-z0-9_-]{{0,31}}$")

        for fname in PERSONA_REQUIRED_FILES:
            fp = pdir / fname
            if not fp.exists():
                issues.append(f"Missing required Persona file: personas/{pid}/{fname}")
                continue
            lines = fp.read_text(encoding="utf-8").splitlines()
            if len(lines) > MAX_FILE_LINES:
                issues.append(f"personas/{pid}/{fname} has {len(lines)} lines (exceeds {MAX_FILE_LINES}-line budget)")

        fdir = pdir / "format_specs"
        if not fdir.exists() or not any(fdir.iterdir()):
            warnings.append(f"personas/{pid}/format_specs/ is empty.")
        else:
            for jf in fdir.glob("*.json"):
                try:
                    data = json.loads(jf.read_text(encoding="utf-8"))
                    if not isinstance(data, dict):
                        issues.append(f"personas/{pid}/format_specs/{jf.name} JSON root must be an object.")
                except json.JSONDecodeError as e:
                    issues.append(f"Invalid JSON in personas/{pid}/format_specs/{jf.name}: {e}")

        # Enforce [LOCKED] Core redlines & detect conflicts
        _, merge_errors = merge_rules(CORE_DIR / "active_rules.md", pdir / "rules_override.md", pid)
        issues.extend(merge_errors)

    scope = f"persona={persona}" if persona else f"Core + {len(targets)} persona(s)"
    print(f"=== MEMORY VALIDATION ({scope}) ===")
    for w in warnings:
        print(f"[WARN] {w}")
    for iss in issues:
        print(f"[FAIL] {iss}")
    if not issues:
        print(f"[PASS] Three-layer memory ({scope}) is valid, concise, and [LOCKED]-compliant.")
    return 1 if issues else 0


def cmd_snapshot(label: str = "") -> str:
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    snap_id = f"{ts}_{re.sub(r'[^a-zA-Z0-9_-]', '', label)}" if label else ts
    dest = SNAPSHOTS_DIR / snap_id
    dest.mkdir(parents=True, exist_ok=True)
    if CORE_DIR.exists():
        shutil.copytree(CORE_DIR, dest / "core")
    if PERSONAS_DIR.exists():
        shutil.copytree(PERSONAS_DIR, dest / "personas")
    print(f"[OK] Snapshot created: {snap_id} -> {dest}")
    return snap_id


def cmd_rollback(snap_id: str):
    src = SNAPSHOTS_DIR / snap_id
    if not src.exists():
        avail = sorted(p.name for p in SNAPSHOTS_DIR.iterdir()) if SNAPSHOTS_DIR.exists() else []
        raise SystemExit(f"Snapshot '{snap_id}' not found. Available: {avail}")
    if CORE_DIR.exists():
        shutil.rmtree(CORE_DIR)
    if PERSONAS_DIR.exists():
        shutil.rmtree(PERSONAS_DIR)
    if (src / "core").exists():
        shutil.copytree(src / "core", CORE_DIR)
    if (src / "personas").exists():
        shutil.copytree(src / "personas", PERSONAS_DIR)
    else:
        PERSONAS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[OK] Rolled back Layer 1 Core + Layer 2 Personas to snapshot '{snap_id}'.")


def cmd_create(persona: str, desc: str, display_name: str, lang: str):
    if not SLUG_RE.match(persona):
        raise SystemExit(f"Invalid persona ID '{persona}'. Use lowercase letters, digits, '-' or '_' (max 32 chars).")
    dest = PERSONAS_DIR / persona
    if dest.exists():
        raise SystemExit(f"Persona '{persona}' already exists at {dest}.")
    tpl = TEMPLATES_DIR / "persona_blank"
    if not tpl.exists():
        raise SystemExit(f"Persona blank template missing at {tpl}.")

    cmd_snapshot(f"before_create_{persona}")
    PERSONAS_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(tpl, dest)

    today = datetime.date.today().isoformat()
    dname = display_name or persona
    meta_txt = f"""# Layer 2 Writing Persona: `{persona}`

- `persona_id`: `{persona}`
- `display_name`: `{dname}`
- `description`: `{desc}`
- `language`: `{lang}`
- `target_scenarios`: `[]`
- `cloned_from`: `NONE`
- `sessions_completed`: `0`
- `default_output_preference`: `User-selectable`
- `last_updated`: `{today}`
"""
    (dest / "persona_meta.md").write_text(meta_txt, encoding="utf-8")

    # If Core has active_default_persona: NONE, promote this first persona as default
    core_meta = CORE_DIR / "twin_meta.md"
    if core_meta.exists() and "`active_default_persona`: `NONE`" in core_meta.read_text(encoding="utf-8"):
        core_meta.write_text(
            core_meta.read_text(encoding="utf-8").replace(
                "`active_default_persona`: `NONE`", f"`active_default_persona`: `{persona}`"
            ),
            encoding="utf-8",
        )
    print(f"[OK] Created Layer 2 persona '{persona}' ({dname}) inheriting Layer 1 Core.")


def cmd_clone(src_id: str, dst_id: str, desc: str, display_name: str):
    if not SLUG_RE.match(dst_id):
        raise SystemExit(f"Invalid target persona ID '{dst_id}'.")
    src = PERSONAS_DIR / src_id
    dst = PERSONAS_DIR / dst_id
    if not src.exists():
        raise SystemExit(f"Source persona '{src_id}' not found. Available: {list_persona_ids()}")
    if dst.exists():
        raise SystemExit(f"Target persona '{dst_id}' already exists.")

    cmd_snapshot(f"before_clone_{src_id}_to_{dst_id}")
    shutil.copytree(src, dst)

    today = datetime.date.today().isoformat()
    old_lang = read_meta_field(src / "persona_meta.md", "language", "zh")
    old_desc = read_meta_field(src / "persona_meta.md", "description", "")
    dname = display_name or dst_id
    new_desc = desc or f"Cloned from {src_id}: {old_desc}"
    meta_txt = f"""# Layer 2 Writing Persona: `{dst_id}`

- `persona_id`: `{dst_id}`
- `display_name`: `{dname}`
- `description`: `{new_desc}`
- `language`: `{old_lang}`
- `target_scenarios`: `[]`
- `cloned_from`: `{src_id}`
- `sessions_completed`: `0`
- `default_output_preference`: `User-selectable`
- `last_updated`: `{today}`
"""
    (dst / "persona_meta.md").write_text(meta_txt, encoding="utf-8")
    (dst / "evolution_log.md").write_text(
        f"# Persona Evolution Log (`{dst_id}`)\n\n## {today} — Cloned from `{src_id}`\n- Initialized from `{src_id}` inheriting Layer 1 Core.\n",
        encoding="utf-8",
    )
    print(f"[OK] Cloned Layer 2 persona '{src_id}' -> '{dst_id}' ({dname}).")


def cmd_delete(persona: str, confirm: bool):
    if not confirm:
        raise SystemExit("Refusing to delete persona without --yes (explicit user confirmation required).")
    pdir = PERSONAS_DIR / persona
    if not pdir.exists():
        raise SystemExit(f"Persona '{persona}' not found.")
    cmd_snapshot(f"before_delete_{persona}")
    shutil.rmtree(pdir)

    # Fix active_default_persona if it pointed to deleted persona
    core_meta = CORE_DIR / "twin_meta.md"
    if core_meta.exists():
        txt = core_meta.read_text(encoding="utf-8")
        if f"`active_default_persona`: `{persona}`" in txt:
            rem = list_persona_ids()
            nxt = rem[0] if rem else "NONE"
            core_meta.write_text(
                txt.replace(f"`active_default_persona`: `{persona}`", f"`active_default_persona`: `{nxt}`"),
                encoding="utf-8",
            )
    print(f"[OK] Deleted Layer 2 persona '{persona}' (prior state snapshotted).")


def cmd_lock_unlock(rule_key: str, lock: bool):
    ar_path = CORE_DIR / "active_rules.md"
    if not ar_path.exists():
        raise SystemExit(f"Core active_rules.md not found: {ar_path}")
    lines = ar_path.read_text(encoding="utf-8").splitlines()
    found = False
    new_lines = []
    for line in lines:
        m = RULE_LINE_RE.match(line)
        if m and m.group(2) == rule_key:
            found = True
            prefix, desc = m.group(1), m.group(5)
            if lock:
                new_lines.append(f"{prefix} [LOCKED]{desc}")
            else:
                new_lines.append(f"{prefix}{desc}")
        else:
            new_lines.append(line)
    if not found:
        raise SystemExit(f"Rule '{rule_key}' not found in core/active_rules.md.")

    cmd_snapshot(f"before_{'lock' if lock else 'unlock'}_{rule_key}")
    ar_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"[OK] Rule '{rule_key}' {'locked ([LOCKED] hard redline)' if lock else 'unlocked (overridable by personas)'} in Layer 1 Core.")


def cmd_promote(persona: str, rule_key: str, lock: bool):
    p_rules_path = PERSONAS_DIR / persona / "rules_override.md"
    c_rules_path = CORE_DIR / "active_rules.md"
    if not p_rules_path.exists():
        raise SystemExit(f"Persona rules file not found: {p_rules_path}")

    p_rules, _ = parse_rules_file(p_rules_path)
    if rule_key not in p_rules:
        raise SystemExit(f"Rule '{rule_key}' not found in personas/{persona}/rules_override.md.")
    c_rules, _ = parse_rules_file(c_rules_path)
    if rule_key in c_rules and c_rules[rule_key]["locked"] and c_rules[rule_key]["value"] != p_rules[rule_key]["value"]:
        raise SystemExit(
            f"Refusing to overwrite [LOCKED] Core rule '{rule_key}'. Run `unlock --rule {rule_key}` first after user confirmation."
        )

    cmd_snapshot(f"before_promote_{persona}_{rule_key}")

    info = p_rules[rule_key]
    lock_tag = " [LOCKED]" if lock else ""
    desc = f" {info['desc']}" if info["desc"] else ""
    new_core_line = f"- `{rule_key}`: **{info['raw']}**{lock_tag}{desc}"

    # Update or append to Core active_rules.md
    c_lines = c_rules_path.read_text(encoding="utf-8").splitlines()
    replaced = False
    out_c_lines = []
    for line in c_lines:
        m = RULE_LINE_RE.match(line)
        if m and m.group(2) == rule_key:
            out_c_lines.append(new_core_line)
            replaced = True
        else:
            out_c_lines.append(line)
    if not replaced:
        out_c_lines = [l for l in out_c_lines if l.strip() != "- Pending user confirmation."]
        out_c_lines.append(new_core_line)
    c_rules_path.write_text("\n".join(out_c_lines) + "\n", encoding="utf-8")

    # Remove redundant rule from persona rules_override.md
    p_lines = p_rules_path.read_text(encoding="utf-8").splitlines()
    out_p_lines = [l for l in p_lines if not (RULE_LINE_RE.match(l) and RULE_LINE_RE.match(l).group(2) == rule_key)]
    p_rules_path.write_text("\n".join(out_p_lines) + "\n", encoding="utf-8")

    print(f"[OK] Promoted rule '{rule_key}' from persona '{persona}' -> Layer 1 Core{' [LOCKED]' if lock else ''}.")


def cmd_reset_l0(confirm: bool):
    if not confirm:
        raise SystemExit("Refusing to reset without --yes (explicit user confirmation required).")
    tpl_core = TEMPLATES_DIR / "core_blank"
    if not tpl_core.exists():
        raise SystemExit(f"Core blank template missing at {tpl_core}.")
    cmd_snapshot("before_reset_l0")
    if CORE_DIR.exists():
        shutil.rmtree(CORE_DIR)
    shutil.copytree(tpl_core, CORE_DIR)
    if PERSONAS_DIR.exists():
        shutil.rmtree(PERSONAS_DIR)
    PERSONAS_DIR.mkdir(parents=True, exist_ok=True)
    print("[OK] Reset Layer 1 Core to clean L0 blank state and cleared all Layer 2 Personas (prior state snapshotted).")


def main():
    parser = argparse.ArgumentParser(description="Three-Layer Digital Twin Memory Manager.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List Layer 1 Core + all Layer 2 Personas")

    sp_st = sub.add_parser("status", help="Show transparent memory dashboard")
    sp_st.add_argument("--persona", default=None, help="Optional Layer 2 Persona ID to show merged Core+Persona view")

    sp_val = sub.add_parser("validate", help="Validate schema, line budgets, JSON, and [LOCKED] redlines")
    sp_val.add_argument("--persona", default=None)
    sp_val.add_argument("--all", action="store_true")

    sp_cr = sub.add_parser("create", help="Create a new blank Layer 2 Persona")
    sp_cr.add_argument("--persona", required=True)
    sp_cr.add_argument("--desc", required=True)
    sp_cr.add_argument("--name", default="")
    sp_cr.add_argument("--lang", default="zh")

    sp_cl = sub.add_parser("clone", help="Clone an existing Layer 2 Persona")
    sp_cl.add_argument("--from", dest="src", required=True)
    sp_cl.add_argument("--to", dest="dst", required=True)
    sp_cl.add_argument("--desc", default="")
    sp_cl.add_argument("--name", default="")

    sp_del = sub.add_parser("delete", help="Delete a Layer 2 Persona (requires --yes)")
    sp_del.add_argument("--persona", required=True)
    sp_del.add_argument("--yes", action="store_true")

    sp_pr = sub.add_parser("promote", help="Promote a Persona rule up to Layer 1 Core")
    sp_pr.add_argument("--persona", required=True)
    sp_pr.add_argument("--rule", required=True)
    sp_pr.add_argument("--lock", action="store_true")

    sp_lk = sub.add_parser("lock", help="Mark a Core rule as [LOCKED] hard redline")
    sp_lk.add_argument("--rule", required=True)

    sp_ul = sub.add_parser("unlock", help="Unlock a [LOCKED] Core rule")
    sp_ul.add_argument("--rule", required=True)

    sp_sn = sub.add_parser("snapshot", help="Snapshot Core + all Personas")
    sp_sn.add_argument("--label", default="")

    sp_rb = sub.add_parser("rollback", help="Restore Core + all Personas from snapshot")
    sp_rb.add_argument("--id", required=True)

    sp_rs = sub.add_parser("reset-l0", help="Reset Core to clean L0 and clear all Personas")
    sp_rs.add_argument("--yes", action="store_true")

    args = parser.parse_args()
    if args.cmd == "list":
        cmd_list()
    elif args.cmd == "status":
        cmd_status(args.persona)
    elif args.cmd == "validate":
        sys.exit(cmd_validate(args.persona, args.all))
    elif args.cmd == "create":
        cmd_create(args.persona, args.desc, args.name, args.lang)
    elif args.cmd == "clone":
        cmd_clone(args.src, args.dst, args.desc, args.name)
    elif args.cmd == "delete":
        cmd_delete(args.persona, args.yes)
    elif args.cmd == "promote":
        cmd_promote(args.persona, args.rule, args.lock)
    elif args.cmd == "lock":
        cmd_lock_unlock(args.rule, True)
    elif args.cmd == "unlock":
        cmd_lock_unlock(args.rule, False)
    elif args.cmd == "snapshot":
        cmd_snapshot(args.label)
    elif args.cmd == "rollback":
        cmd_rollback(args.id)
    elif args.cmd == "reset-l0":
        cmd_reset_l0(args.yes)


if __name__ == "__main__":
    main()
