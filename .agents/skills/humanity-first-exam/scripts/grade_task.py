#!/usr/bin/env python3
"""Automated grader and trap diagnostics for Humanity's First Exam (HFE) tasks."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


def _extract_focus_text(raw: str) -> str:
    """Prefer text after 'Answer:' or 'Therefore,', or the last non-empty line."""
    text = raw.strip()
    m = re.search(r"(?:final\s+answer|answer)\s*[:\-]\s*(.+)$", text, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()
    m_th = re.search(r"\b(?:therefore|thus|hence)\b[,:\s]+(.+)$", text, re.IGNORECASE | re.DOTALL)
    if m_th:
        return m_th.group(1).strip()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if len(lines) > 1 else text


def parse_number_set(raw: str) -> Set[int]:
    focus = _extract_focus_text(raw)
    low = focus.lower().strip()
    if low in ("none", "zero", "0", "[]", "{}"):
        return set()
    nums = [int(x) for x in re.findall(r"-?\d+", focus)]
    if not nums and re.search(r"\b(none|no\s+jars?|empty|neither)\b", low):
        return set()
    if re.match(r"^(?:none|no\s+jars?|empty|neither)\b", low):
        return set()
    return set(nums)


def parse_number(raw: str) -> Optional[float]:
    focus = _extract_focus_text(raw)
    matches = re.findall(r"-?\d+(?:\.\d+)?", focus)
    if not matches:
        return None
    return float(matches[-1])


def parse_time_str(raw: str) -> Optional[str]:
    focus = _extract_focus_text(raw)
    m = re.search(r"\b(\d{1,2})\s*:\s*(\d{2})\b", focus)
    if not m:
        return None
    hr = int(m.group(1))
    mn = int(m.group(2))
    if hr == 0:
        hr = 12
    return f"{hr:02d}:{mn:02d}"


def parse_choice(raw: str, case_sensitive: bool = False) -> str:
    focus = _extract_focus_text(raw).strip().strip(".,;:\"'()[]{}")
    if len(focus) > 1:
        m = re.search(r"\b([A-Za-z])\b", focus)
        if m:
            focus = m.group(1)
    return focus if case_sensitive else focus.upper()


def _parse_for_mode(raw: str, grading: Dict[str, Any]) -> Any:
    mode = grading["mode"]
    if mode == "exact_set":
        return sorted(parse_number_set(raw))
    if mode == "exact_number":
        return parse_number(raw)
    if mode == "exact_time":
        return parse_time_str(raw)
    if mode == "exact_choice":
        return parse_choice(raw, case_sensitive=grading.get("case_sensitive", False))
    if mode == "exact_mapping":
        pairs = re.findall(r"(\w+)\s*(?:->|:|=)\s*(\w+)", raw)
        return {k.upper(): v.upper() for k, v in pairs}
    raise ValueError(f"Unsupported grading mode: {mode}")


def grade_single_task(task: Dict[str, Any], prediction: str) -> Dict[str, Any]:
    """Grade one prediction string against a loaded task dict."""
    grading = task["grading"]
    mode = grading["mode"]
    gt_val = task["ground_truth"]["value"]

    parsed = _parse_for_mode(prediction, grading)
    correct = False
    soft_f1: Optional[float] = None
    diagnostics: Dict[str, Any] = {}

    if mode == "exact_set":
        gt_set = {int(x) for x in gt_val}
        pred_set = set(parsed)
        correct = pred_set == gt_set
        if not gt_set and not pred_set:
            soft_f1 = 1.0
        elif not gt_set or not pred_set:
            soft_f1 = 0.0
        else:
            tp = len(gt_set & pred_set)
            soft_f1 = round((2.0 * tp) / (len(gt_set) + len(pred_set)), 4)
        diagnostics["false_positives"] = sorted(pred_set - gt_set)
        diagnostics["false_negatives"] = sorted(gt_set - pred_set)
    elif mode == "exact_number":
        tol = float(grading.get("numeric_tolerance", 0))
        if parsed is not None:
            correct = abs(float(parsed) - float(gt_val)) <= tol
    elif mode == "exact_time":
        correct = parsed == parse_time_str(str(gt_val))
    elif mode == "exact_choice":
        cs = grading.get("case_sensitive", False)
        gt_norm = str(gt_val) if cs else str(gt_val).upper()
        correct = parsed == gt_norm
    elif mode == "exact_mapping":
        gt_norm = {str(k).upper(): str(v).upper() for k, v in dict(gt_val).items()}
        correct = parsed == gt_norm

    triggered_traps: List[str] = []
    if not correct:
        for trap in task.get("agent_traps", []):
            for t_ans in trap.get("trap_answers", []):
                t_parsed = _parse_for_mode(str(t_ans), grading)
                if parsed == t_parsed:
                    triggered_traps.append(trap["trap_id"])
                    break

    return {
        "task_id": task["task_id"],
        "difficulty": task["difficulty"],
        "correct": correct,
        "score": 1.0 if correct else 0.0,
        "soft_f1": soft_f1,
        "ground_truth": task["ground_truth"]["display"],
        "raw_prediction": prediction,
        "parsed_prediction": parsed,
        "triggered_traps": triggered_traps,
        "diagnostics": diagnostics,
    }


def grade_path(target: Path, prediction: Optional[str], predictions_file: Optional[Path]) -> Dict[str, Any]:
    manifest_file = target / "manifest.json"
    if manifest_file.is_file():
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        if predictions_file is None and prediction is None:
            raise ValueError("Provide --prediction or --predictions-file for a gradient bundle")
        preds_map: Dict[str, str] = {}
        if predictions_file is not None:
            preds_map = json.loads(predictions_file.read_text(encoding="utf-8"))

        results = []
        for tier in manifest["tiers"]:
            diff = tier["difficulty"]
            tier_task = json.loads((target / tier["path"] / "task.json").read_text(encoding="utf-8"))
            pred_str = preds_map.get(tier_task["task_id"]) or preds_map.get(diff) or prediction
            if pred_str is None:
                raise ValueError(f"Missing prediction for tier '{diff}' ({tier_task['task_id']})")
            results.append(grade_single_task(tier_task, pred_str))

        avg_score = round(sum(r["score"] for r in results) / len(results), 4)
        return {
            "bundle": str(target),
            "mode": "gradient",
            "overall_accuracy": avg_score,
            "tier_results": results,
        }

    task = json.loads((target / "task.json").read_text(encoding="utf-8"))
    if prediction is None and predictions_file is not None:
        preds_map = json.loads(predictions_file.read_text(encoding="utf-8"))
        prediction = preds_map.get(task["task_id"]) or preds_map.get(task["difficulty"])
    if prediction is None:
        raise ValueError("Provide --prediction or a matching key in --predictions-file")
    return grade_single_task(task, prediction)


def main() -> int:
    parser = argparse.ArgumentParser(description="Grade predictions against an HFE task or gradient bundle.")
    parser.add_argument("path", help="Path to task directory or gradient bundle directory.")
    parser.add_argument("--prediction", help="Raw prediction text from an agent.")
    parser.add_argument("--predictions-file", help="JSON file mapping difficulty or task_id -> prediction.")
    args = parser.parse_args()

    preds_path = Path(args.predictions_file) if args.predictions_file else None
    report = grade_path(Path(args.path), args.prediction, preds_path)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
