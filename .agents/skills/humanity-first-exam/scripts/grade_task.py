#!/usr/bin/env python3
"""Automated grader, rubric evaluator, and reproducibility reporter for HFE tasks."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple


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


def _normalize_text_atom(text: str, case_sensitive: bool = False) -> str:
    cleaned = re.sub(r"\s+", " ", text.strip().strip(".,;:\"'()[]{}"))
    return cleaned if case_sensitive else cleaned.lower()


def parse_exact_text(
    raw: str,
    separator: Optional[str] = None,
    case_sensitive: bool = False,
    order_sensitive: bool = True,
) -> Any:
    focus = _extract_focus_text(raw).strip()
    if separator:
        items = [
            _normalize_text_atom(part, case_sensitive=case_sensitive)
            for part in focus.split(separator)
        ]
        items = [it for it in items if it]
        return items if order_sensitive else sorted(items)
    return _normalize_text_atom(focus, case_sensitive=case_sensitive)


def _phrase_in_text(phrase: str, text: str, case_sensitive: bool = False) -> bool:
    norm_phrase = re.sub(r"\s+", " ", phrase.strip())
    norm_text = re.sub(r"\s+", " ", text.strip())
    if not norm_phrase:
        return False
    flags = 0 if case_sensitive else re.IGNORECASE
    pattern = re.escape(norm_phrase)
    if norm_phrase[0].isalnum():
        pattern = r"\b" + pattern
    if norm_phrase[-1].isalnum():
        pattern = pattern + r"\b"
    return bool(re.search(pattern, norm_text, flags))


def _grade_rubric(prediction: str, grading: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    rubric = grading.get("rubric", {})
    case_sensitive = bool(grading.get("case_sensitive", False))
    focus = _extract_focus_text(prediction)

    missing_required: List[Any] = []
    matched_required: List[str] = []

    for req in rubric.get("must_include_all", []):
        alternatives: Sequence[str] = [req] if isinstance(req, str) else list(req)
        hit = next((alt for alt in alternatives if _phrase_in_text(alt, prediction, case_sensitive)), None)
        if hit is None:
            missing_required.append(req)
        else:
            matched_required.append(hit)

    must_any = rubric.get("must_include_any", [])
    if must_any:
        hit_any = next((opt for opt in must_any if _phrase_in_text(opt, prediction, case_sensitive)), None)
        if hit_any is None:
            missing_required.append({"any_of": must_any})
        else:
            matched_required.append(hit_any)

    forbidden = list(rubric.get("must_not_include", [])) + list(rubric.get("wrong_answers", []))
    matched_forbidden = [
        bad for bad in forbidden if _phrase_in_text(str(bad), focus, case_sensitive)
    ]

    correct = len(missing_required) == 0 and len(matched_forbidden) == 0
    diagnostics = {
        "rubric_summary": rubric.get("summary", ""),
        "matched_required": matched_required,
        "missing_required": missing_required,
        "matched_forbidden": matched_forbidden,
    }
    return correct, diagnostics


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
    if mode == "exact_text":
        return parse_exact_text(
            raw,
            separator=grading.get("separator"),
            case_sensitive=grading.get("case_sensitive", False),
            order_sensitive=grading.get("order_sensitive", True),
        )
    if mode == "rubric":
        return _normalize_text_atom(_extract_focus_text(raw), case_sensitive=grading.get("case_sensitive", False))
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
    elif mode == "exact_text":
        sep = grading.get("separator")
        cs = grading.get("case_sensitive", False)
        order_sens = grading.get("order_sensitive", True)
        candidates = [gt_val] + list(grading.get("accepted_values", []))
        norm_candidates = []
        for cand in candidates:
            if isinstance(cand, list):
                normed = [_normalize_text_atom(str(x), case_sensitive=cs) for x in cand]
                norm_candidates.append(normed if order_sens else sorted(normed))
            else:
                norm_candidates.append(
                    parse_exact_text(str(cand), separator=sep, case_sensitive=cs, order_sensitive=order_sens)
                )
        correct = parsed in norm_candidates
    elif mode == "rubric":
        correct, diagnostics = _grade_rubric(prediction, grading)

    triggered_traps: List[str] = []
    if not correct:
        focus = _extract_focus_text(prediction)
        cs = bool(grading.get("case_sensitive", False))
        for trap in task.get("agent_traps", []):
            for t_ans in trap.get("trap_answers", []):
                if mode == "rubric":
                    if _phrase_in_text(str(t_ans), focus, case_sensitive=cs):
                        triggered_traps.append(trap["trap_id"])
                        break
                else:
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


def grade_reproducibility(
    trials: Sequence[Dict[str, Any]],
    default_task_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Grade repeated runs, reworded prompts, and surface-detail variants per model."""
    graded_trials: List[Dict[str, Any]] = []
    by_model: Dict[str, List[Dict[str, Any]]] = {}

    for idx, trial in enumerate(trials):
        t_path = Path(trial["task_path"]) if trial.get("task_path") else default_task_path
        if t_path is None:
            raise ValueError(f"Trial {idx} missing 'task_path' and no default task directory was provided")
        task_file = t_path / "task.json" if t_path.is_dir() else t_path
        task = json.loads(task_file.read_text(encoding="utf-8"))

        res = grade_single_task(task, str(trial["prediction"]))
        model = str(trial.get("model", "unknown"))
        variant = str(trial.get("variant", "original"))
        entry = {
            "model": model,
            "variant": variant,
            **res,
        }
        graded_trials.append(entry)
        by_model.setdefault(model, []).append(entry)

    model_summaries: Dict[str, Dict[str, Any]] = {}
    for model, entries in by_model.items():
        total = len(entries)
        passed = sum(1 for e in entries if e["correct"])
        failed = total - passed
        variants_failed = sorted({e["variant"] for e in entries if not e["correct"]})
        variants_tested = sorted({e["variant"] for e in entries})
        reproducible_failure = failed >= 2 and (failed / total) >= 0.5
        model_summaries[model] = {
            "total_trials": total,
            "passed": passed,
            "failed": failed,
            "failure_rate": round(failed / total, 4) if total else 0.0,
            "variants_tested": variants_tested,
            "variants_failed": variants_failed,
            "reproducible_failure": reproducible_failure,
        }

    return {
        "mode": "reproducibility",
        "model_summaries": model_summaries,
        "trials": graded_trials,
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
    parser.add_argument("path", nargs="?", help="Path to task directory or gradient bundle directory.")
    parser.add_argument("--prediction", help="Raw prediction text from an agent.")
    parser.add_argument("--predictions-file", help="JSON file mapping difficulty or task_id -> prediction.")
    parser.add_argument(
        "--repro-file",
        help="JSON file with list of reproducibility trial objects ({model, variant, prediction, task_path?}).",
    )
    args = parser.parse_args()

    if args.repro_file:
        trials = json.loads(Path(args.repro_file).read_text(encoding="utf-8"))
        default_path = Path(args.path) if args.path else None
        report = grade_reproducibility(trials, default_task_path=default_path)
        print(json.dumps(report, indent=2))
        return 0

    if not args.path:
        parser.error("path is required unless --repro-file is provided")

    preds_path = Path(args.predictions_file) if args.predictions_file else None
    report = grade_path(Path(args.path), args.prediction, preds_path)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
