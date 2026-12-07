#!/usr/bin/env python3
"""Validator for Humanity's First Exam (HFE) task bundles and gradient manifests."""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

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
}


def _check_png(path: Path) -> Tuple[bool, str]:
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
    return True, f"{width}x{height}"


def validate_single_task(task_dir: Path) -> List[str]:
    """Return a list of validation errors (empty list means valid)."""
    errors: List[str] = []
    task_file = task_dir / "task.json"
    if not task_file.is_file():
        return [f"Missing task.json in {task_dir}"]

    try:
        task: Dict[str, Any] = json.loads(task_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in {task_file}: {exc}"]

    for field in REQUIRED_TASK_FIELDS:
        if field not in task:
            errors.append(f"Missing required field '{field}' in {task_file}")

    if task.get("difficulty") not in ("easy", "medium", "hard"):
        errors.append(f"Invalid difficulty '{task.get('difficulty')}' (expected easy/medium/hard)")

    img_rel = task.get("image_path")
    if isinstance(img_rel, str):
        ok, info = _check_png(task_dir / img_rel)
        if not ok:
            errors.append(info)
    else:
        errors.append("image_path must be a string")

    gt = task.get("ground_truth", {})
    if not isinstance(gt, dict) or "value" not in gt or "display" not in gt:
        errors.append("ground_truth must contain 'value' and 'display'")

    grading = task.get("grading", {})
    if not isinstance(grading, dict) or grading.get("mode") not in VALID_GRADING_MODES:
        errors.append(f"grading.mode must be one of {sorted(VALID_GRADING_MODES)}")

    # Ensure ground truth is not accidentally listed as a trap answer.
    gt_disp = str(gt.get("display", "")).strip().lower()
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

    if archetype == "jar_buttons" and isinstance(meta, dict) and "jars" in meta:
        thresh = meta.get("threshold", 7)
        jars = meta["jars"]
        has_zero_red = any(j.get("red_count", 0) == 0 for j in jars)
        if has_zero_red and "between 1" not in prompt_low and "at least 1" not in prompt_low:
            errors.append(
                "Ambiguity error: jar_buttons contains 0-red jar(s) without 'between 1' or 'at least 1' bound in prompt"
            )
        expected = [j["jar"] for j in jars if 1 <= j["red_count"] <= thresh]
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

    return errors


def validate_bundle(target: Path) -> Tuple[bool, List[str]]:
    """Validate either a single task folder or a gradient bundle with manifest.json."""
    manifest_file = target / "manifest.json"
    if manifest_file.is_file():
        errors: List[str] = []
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return False, [f"Invalid JSON in {manifest_file}: {exc}"]
        tiers = manifest.get("tiers", [])
        seen_diffs = set()
        for tier in tiers:
            diff = tier.get("difficulty")
            seen_diffs.add(diff)
            tier_dir = target / str(tier.get("path", diff))
            tier_errors = validate_single_task(tier_dir)
            errors.extend(f"[{diff}] {e}" for e in tier_errors)
        if seen_diffs != {"easy", "medium", "hard"}:
            errors.append(f"Gradient manifest must cover easy/medium/hard; found {sorted(seen_diffs)}")
        return len(errors) == 0, errors

    errors = validate_single_task(target)
    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an HFE task bundle or gradient directory.")
    parser.add_argument("path", help="Path to task directory or gradient bundle directory.")
    args = parser.parse_args()

    target = Path(args.path)
    ok, errors = validate_bundle(target)
    if ok:
        print(f"VALID: {target}")
        return 0
    print(f"INVALID: {target}", file=sys.stderr)
    for err in errors:
        print(f"  - {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
