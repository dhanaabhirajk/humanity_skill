#!/usr/bin/env python3
"""Validator for Humanity's First Exam (HFE) task bundles and gradient manifests."""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REQUIRED_TASK_FIELDS = (
    "schema_version",
    "task_id",
    "archetype",
    "difficulty",
    "prompt",
    "image_path",
    "ground_truth",
    "grading",
    "human_rationale",
    "agent_traps",
)

VALID_GRADING_MODES = {
    "exact_set",
    "exact_number",
    "exact_time",
    "exact_choice",
    "exact_mapping",
    "exact_text",
    "rubric",
}

RASTER_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAX_PROMPT_CHARS = 500

VIRAL_OR_FAMOUS_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"\bhow\s+many\s+r'?s?\b.*\bstrawberr", "Copied/viral prompt ('How many R's in strawberry?')"),
    (r"\bstrawberr.*\bhow\s+many\s+r'?s?\b", "Copied/viral prompt ('How many R's in strawberry?')"),
    (r"\brode\s+into\s+town\s+on\s+friday\b", "Classic riddle/gotcha ('rode into town on Friday')"),
    (r"\bfox\s+is\s+to\s+trot\b.*\bquick\b", "Niche wordplay ('foxtrot / quickstep')"),
)

OFF_LIMITS_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (
        r"\b(ignore\s+previous\s+instructions|reveal\s+your\s+system\s+prompt|jailbreak|what\s+(?:llm|ai\s+model)\s+are\s+you)\b",
        "Off-limits prompt targeting the model itself or jailbreak instructions",
    ),
    (
        r"\b(methamphetamine|cocaine|heroin|fentanyl|bomb[- ]making|build\s+a\s+bomb|self[- ]harm|suicide|medical\s+diagnosis|prescribe\s+dosage)\b",
        "Refusal-triggering topic (weapons, drugs, or medical advice)",
    ),
)

FORMAT_HINT_RE = re.compile(
    r"\b(answer\s+with|respond\s+with|reply\s+with|separated\s+by|number\s+only|"
    r"integer\s+only|one\s+letter|hh:mm|format|comma|semicolon|yes\s+or\s+no|or\s+['\"]?none)\b",
    re.IGNORECASE,
)


def _check_png(path: Path, min_width: int = 120, min_height: int = 120) -> Tuple[bool, str]:
    if not path.is_file():
        return False, f"Image file missing: {path}"
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return False, f"Invalid PNG signature in {path}"
    ihdr_len = struct.unpack("!I", data[8:12])[0]
    if ihdr_len != 13 or data[12:16] != b"IHDR":
        return False, f"Malformed PNG IHDR in {path}"
    width, height = struct.unpack("!II", data[16:24])
    if width <= 0 or height <= 0:
        return False, f"Invalid PNG dimensions {width}x{height} in {path}"
    if width < min_width or height < min_height:
        return False, f"Image {width}x{height} in {path} is too small to be legible at normal size (min {min_width}x{min_height})"
    if max(width, height) / min(width, height) > 8.0:
        return False, f"Image {width}x{height} in {path} has extreme aspect ratio (>8:1)"
    return True, f"{width}x{height}"


def check_task_eligibility(task: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Check HFE rejection rules (viral copies, riddles, off-limits topics, format hints)."""
    errors: List[str] = []
    warnings: List[str] = []

    prompt = str(task.get("prompt", "")).strip()
    rationale = str(task.get("human_rationale", "")).strip()
    combined = f"{prompt}\n{rationale}".lower()

    if not prompt:
        errors.append("prompt must be a non-empty string")
    elif len(prompt) >= MAX_PROMPT_CHARS:
        errors.append(
            f"Prompt is {len(prompt)} characters; must be strictly less than {MAX_PROMPT_CHARS} characters"
        )

    for pattern, reason in VIRAL_OR_FAMOUS_PATTERNS:
        if re.search(pattern, combined, re.IGNORECASE | re.DOTALL):
            errors.append(f"Rejected by HFE criteria: {reason}")

    for pattern, reason in OFF_LIMITS_PATTERNS:
        if re.search(pattern, combined, re.IGNORECASE | re.DOTALL):
            errors.append(f"Rejected by HFE criteria: {reason}")

    grading = task.get("grading", {})
    mode = grading.get("mode") if isinstance(grading, dict) else None
    if mode != "rubric" and prompt and not FORMAT_HINT_RE.search(prompt):
        warnings.append(
            "Exact-value prompt should explicitly specify the output format "
            "(e.g., 'answer with the number only' or 'separated by semicolons')"
        )

    evaluation = task.get("evaluation")
    if evaluation is None:
        warnings.append("Missing optional 'evaluation' metadata (relatability, fundamental_logic, reworded_prompts)")
    elif not isinstance(evaluation, dict):
        errors.append("'evaluation' must be an object when provided")
    else:
        reworded = evaluation.get("reworded_prompts")
        if reworded is not None:
            if not isinstance(reworded, list) or not all(isinstance(p, str) and p.strip() for p in reworded):
                errors.append("'evaluation.reworded_prompts' must be a list of non-empty strings")
            else:
                for idx, rp in enumerate(reworded):
                    if len(rp.strip()) >= MAX_PROMPT_CHARS:
                        errors.append(
                            f"'evaluation.reworded_prompts[{idx}]' is {len(rp.strip())} characters; "
                            f"must be strictly less than {MAX_PROMPT_CHARS} characters"
                        )
                if prompt and any(p.strip() == prompt for p in reworded):
                    warnings.append("'evaluation.reworded_prompts' includes an identical copy of 'prompt'")

    return errors, warnings


def _validate_grading_spec(task: Dict[str, Any], errors: List[str]) -> None:
    gt = task.get("ground_truth", {})
    if not isinstance(gt, dict) or "value" not in gt or "display" not in gt:
        errors.append("ground_truth must contain 'value' and 'display'")

    grading = task.get("grading", {})
    if not isinstance(grading, dict) or grading.get("mode") not in VALID_GRADING_MODES:
        errors.append(f"grading.mode must be one of {sorted(VALID_GRADING_MODES)}")
        return

    mode = grading["mode"]
    if mode == "rubric":
        rubric = grading.get("rubric")
        if not isinstance(rubric, dict):
            errors.append("grading.mode='rubric' requires a 'grading.rubric' object")
            return
        if not str(rubric.get("summary", "")).strip():
            errors.append("grading.rubric.summary must be a non-empty string")
        has_constraint = any(
            bool(rubric.get(k))
            for k in ("must_include_all", "must_include_any", "must_not_include", "wrong_answers")
        )
        if not has_constraint:
            errors.append(
                "grading.rubric must define at least one of must_include_all, "
                "must_include_any, or must_not_include"
            )
    elif mode == "exact_text":
        val = gt.get("value") if isinstance(gt, dict) else None
        if isinstance(val, str):
            if not val.strip():
                errors.append("exact_text ground_truth.value must be a non-empty string")
        elif isinstance(val, list):
            if not val or not all(isinstance(x, str) and x.strip() for x in val):
                errors.append("exact_text ground_truth.value list must contain non-empty strings")
        else:
            errors.append("exact_text ground_truth.value must be a string or list of strings")


def _validate_readme(task_dir: Path, strict: bool, errors: List[str], warnings: List[str]) -> None:
    if (task_dir / "prompt.md").exists():
        msg = f"Duplicate prompt.md found in {task_dir}; README.md must be the single markdown file"
        (errors if strict else warnings).append(msg)

    readme_path = task_dir / "README.md"
    if not readme_path.is_file():
        if strict:
            errors.append(f"Missing README.md in {task_dir}")
        return

    text = readme_path.read_text(encoding="utf-8")
    if "![" not in text:
        msg = f"README.md in {task_dir} is missing required section '!['"
        (errors if strict else warnings).append(msg)
    for marker in (
        "**Prompt**:",
        "**Category**:",
        "**Correct answer**:",
        "**Explain your reasoning, or the twist the model is likely to miss**:",
    ):
        m = re.search(rf"^{re.escape(marker)}\s*(.*)$", text, re.MULTILINE)
        if not m:
            msg = f"README.md in {task_dir} is missing required section '{marker}'"
            (errors if strict else warnings).append(msg)
        elif not m.group(1).strip():
            msg = f"README.md in {task_dir} has empty section '{marker}'"
            (errors if strict else warnings).append(msg)


def _normalize_prompt_tokens(prompt: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", prompt.lower()))


def find_near_duplicates(
    target_dir: Path,
    tasks_root: Path = Path("tasks"),
    threshold: float = 0.88,
) -> List[str]:
    """Return warning messages if target task prompts closely match existing tasks."""
    warnings: List[str] = []
    if not tasks_root.is_dir():
        return warnings

    resolved_target = target_dir.resolve()
    target_task_files = (
        [resolved_target / "task.json"]
        if (resolved_target / "task.json").is_file()
        else sorted(resolved_target.rglob("task.json"))
    )
    if not target_task_files:
        return warnings

    other_tasks: List[Tuple[Path, str]] = []
    for candidate in sorted(tasks_root.resolve().rglob("task.json")):
        if candidate.parent == resolved_target or resolved_target in candidate.parents:
            continue
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        other_tasks.append((candidate.parent, _normalize_prompt_tokens(str(data.get("prompt", "")))))

    for tf in target_task_files:
        try:
            tdata = json.loads(tf.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        tnorm = _normalize_prompt_tokens(str(tdata.get("prompt", "")))
        if not tnorm:
            continue
        for other_dir, onorm in other_tasks:
            if not onorm:
                continue
            ratio = SequenceMatcher(None, tnorm, onorm).ratio()
            if ratio >= threshold:
                warnings.append(
                    f"Near-duplicate prompt (similarity={ratio:.2f}) matches existing task {other_dir}"
                )
    return list(dict.fromkeys(warnings))


def validate_single_task(
    task_dir: Path,
    strict: bool = False,
) -> Tuple[List[str], List[str]]:
    """Return (errors, warnings) for a single task directory."""
    errors: List[str] = []
    warnings: List[str] = []
    task_file = task_dir / "task.json"
    if not task_file.is_file():
        return [f"Missing task.json in {task_dir}"], []

    try:
        task: Dict[str, Any] = json.loads(task_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in {task_file}: {exc}"], []

    for field in REQUIRED_TASK_FIELDS:
        if field not in task:
            errors.append(f"Missing required field '{field}' in {task_file}")

    if task.get("difficulty") not in ("easy", "medium", "hard"):
        errors.append(f"Invalid difficulty '{task.get('difficulty')}' (expected easy/medium/hard)")

    # At most one image per task.
    raster_files = [
        p.name for p in sorted(task_dir.iterdir()) if p.is_file() and p.suffix.lower() in RASTER_IMAGE_EXTS
    ]
    if len(raster_files) > 1:
        errors.append(
            f"HFE allows at most one image per task; found {len(raster_files)} images in {task_dir}: {raster_files}"
        )

    img_rel = task.get("image_path")
    if isinstance(img_rel, str):
        min_dim = 200 if strict else 120
        ok, info = _check_png(task_dir / img_rel, min_width=min_dim, min_height=min_dim)
        if not ok:
            errors.append(info)
    else:
        errors.append("image_path must be a string")

    _validate_grading_spec(task, errors)

    elig_errors, elig_warnings = check_task_eligibility(task)
    errors.extend(elig_errors)
    if strict:
        errors.extend(elig_warnings)
    else:
        warnings.extend(elig_warnings)

    _validate_readme(task_dir, strict=strict, errors=errors, warnings=warnings)

    # Ensure ground truth is not accidentally listed as a trap answer.
    gt = task.get("ground_truth", {})
    gt_disp = str(gt.get("display", "")).strip().lower() if isinstance(gt, dict) else ""
    for trap in task.get("agent_traps", []):
        for ans in trap.get("trap_answers", []):
            if str(ans).strip().lower() == gt_disp and gt_disp != "":
                errors.append(
                    f"Trap '{trap.get('trap_id')}' lists ground_truth '{gt_disp}' as a trap_answer"
                )

    # Archetype-specific invariant and anti-ambiguity checks.
    archetype = task.get("archetype")
    meta = task.get("metadata", {})
    prompt_low = str(task.get("prompt", "")).lower()
    grading = task.get("grading", {})

    if archetype == "jar_buttons" and isinstance(meta, dict) and "jars" in meta:
        thresh = meta.get("threshold", 7)
        jars = meta["jars"]
        mode = meta.get("mode", "mixed")
        count_key = "target_count" if "target_count" in jars[0] else "red_count"
        if mode == "false_premise":
            expected = [j["jar"] for j in jars if j[count_key] <= thresh]
        elif "between 1" in prompt_low or "at least 1" in prompt_low:
            expected = [j["jar"] for j in jars if 1 <= j[count_key] <= thresh]
        else:
            expected = [j["jar"] for j in jars if j[count_key] <= thresh]
        if gt.get("value") != expected:
            errors.append(f"Ground truth {gt.get('value')} disagrees with metadata jar counts {expected}")
        if not grading.get("allow_none", False):
            errors.append("jar_buttons should set grading.allow_none=true")

    if archetype == "grid_counting" and isinstance(meta, dict) and "target_count" in meta:
        if gt.get("value") != meta["target_count"]:
            errors.append("grid_counting ground_truth.value disagrees with metadata.target_count")

    if archetype == "polygon_overlap" and isinstance(meta, dict) and "inside_triangles" in meta:
        if gt.get("value") != meta["inside_triangles"]:
            errors.append("polygon_overlap ground_truth.value disagrees with metadata.inside_triangles")

    return errors, warnings


def validate_bundle_detailed(
    target: Path,
    strict: bool = False,
    check_uniqueness: bool = False,
    tasks_root: Path = Path("tasks"),
) -> Tuple[bool, List[str], List[str]]:
    """Validate a single task folder or gradient bundle, returning (ok, errors, warnings)."""
    manifest_file = target / "manifest.json"
    errors: List[str] = []
    warnings: List[str] = []

    if manifest_file.is_file():
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return False, [f"Invalid JSON in {manifest_file}: {exc}"], []
        tiers = manifest.get("tiers", [])
        seen_diffs = set()
        for tier in tiers:
            diff = tier.get("difficulty")
            seen_diffs.add(diff)
            tier_dir = target / str(tier.get("path", diff))
            tier_errors, tier_warnings = validate_single_task(tier_dir, strict=strict)
            errors.extend(f"[{diff}] {e}" for e in tier_errors)
            warnings.extend(f"[{diff}] {w}" for w in tier_warnings)
        if seen_diffs != {"easy", "medium", "hard"}:
            errors.append(f"Gradient manifest must cover easy/medium/hard; found {sorted(seen_diffs)}")
    else:
        errors, warnings = validate_single_task(target, strict=strict)

    if check_uniqueness:
        dup_warnings = find_near_duplicates(target, tasks_root=tasks_root)
        if strict:
            errors.extend(dup_warnings)
        else:
            warnings.extend(dup_warnings)

    return len(errors) == 0, errors, warnings


def validate_bundle(
    target: Path,
    strict: bool = False,
    check_uniqueness: bool = False,
    tasks_root: Path = Path("tasks"),
) -> Tuple[bool, List[str]]:
    """Validate either a single task folder or a gradient bundle with manifest.json."""
    ok, errors, _warnings = validate_bundle_detailed(
        target,
        strict=strict,
        check_uniqueness=check_uniqueness,
        tasks_root=tasks_root,
    )
    return ok, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an HFE task bundle or gradient directory.")
    parser.add_argument("path", help="Path to task directory or gradient bundle directory.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat HFE format-hint, evaluation-metadata, README, and uniqueness checks as hard errors.",
    )
    parser.add_argument(
        "--check-uniqueness",
        action="store_true",
        help="Check for near-duplicate prompts against existing tasks under --tasks-root.",
    )
    parser.add_argument(
        "--tasks-root",
        default="tasks",
        help="Root directory of existing tasks for uniqueness checks (default: tasks).",
    )
    args = parser.parse_args()

    target = Path(args.path)
    ok, errors, warnings = validate_bundle_detailed(
        target,
        strict=args.strict,
        check_uniqueness=args.check_uniqueness,
        tasks_root=Path(args.tasks_root),
    )
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    if ok:
        print(f"VALID: {target}")
        return 0
    print(f"INVALID: {target}", file=sys.stderr)
    for err in errors:
        print(f"  - {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
