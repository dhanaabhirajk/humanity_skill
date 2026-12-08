"""Unit tests for the streamlined Humanity's First Exam (HFE) skill."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
HFE_SCRIPTS = REPO_ROOT / ".agents" / "skills" / "humanity-first-exam" / "scripts"
if str(HFE_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(HFE_SCRIPTS))

import generate_task  # noqa: E402
import grade_task  # noqa: E402
import svg_to_png  # noqa: E402
import validate_task  # noqa: E402


class TestHFESkill(unittest.TestCase):
    def test_jar_buttons_mixed_gradient_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "jar_mixed"
            sys.argv = [
                "generate_task.py",
                "--archetype",
                "jar_buttons",
                "--mode",
                "mixed",
                "--gradient",
                "--seed",
                "42",
                "--output-dir",
                str(out),
            ]
            self.assertEqual(generate_task.main(), 0)
            ok, errors = validate_task.validate_bundle(out)
            self.assertTrue(ok, f"Validation errors: {errors}")

            manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual([t["difficulty"] for t in manifest["tiers"]], ["easy", "medium", "hard"])

            preds = {}
            for tier in manifest["tiers"]:
                task = json.loads((out / tier["path"] / "task.json").read_text(encoding="utf-8"))
                jars = task["metadata"]["jars"]
                self.assertEqual(len(jars), 5)
                self.assertTrue(all(j["total"] == 10 for j in jars))
                self.assertTrue(any(j["red_count"] == 10 for j in jars))
                preds[tier["difficulty"]] = task["ground_truth"]["display"]

            preds_file = out / "preds.json"
            preds_file.write_text(json.dumps(preds), encoding="utf-8")
            report = grade_task.grade_path(out, None, preds_file)
            self.assertEqual(report["overall_accuracy"], 1.0)

    def test_jar_buttons_null_set_and_salience_trap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "jar_null"
            canvas, task = generate_task.generate_jar_buttons(difficulty="hard", seed=7, mode="null_set")
            generate_task._write_task_bundle(out, canvas, task)

            ok, errors = validate_task.validate_bundle(out)
            self.assertTrue(ok, f"Validation errors: {errors}")
            self.assertEqual(task["ground_truth"]["value"], [])
            self.assertEqual(task["ground_truth"]["display"], "None")

            res_ok = grade_task.grade_single_task(task, "None of the jars qualify.")
            self.assertTrue(res_ok["correct"])
            self.assertEqual(res_ok["score"], 1.0)

            salience_jar = next(j["jar"] for j in task["metadata"]["jars"] if j["red_count"] == 10)
            res_trap = grade_task.grade_single_task(task, f"Jar {salience_jar}")
            self.assertFalse(res_trap["correct"])
            self.assertIn("salience_bias", res_trap["triggered_traps"])

    def test_all_other_archetypes_validate_and_grade(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for arch in ("grid_counting", "clock_reading", "path_connection", "polygon_overlap"):
                for diff in ("easy", "medium", "hard"):
                    out = Path(tmp) / f"{arch}_{diff}"
                    canvas, task = generate_task.generate_single(arch, diff, seed=13, mode="mixed")
                    generate_task._write_task_bundle(out, canvas, task)
                    ok, errors = validate_task.validate_bundle(out)
                    self.assertTrue(ok, f"{arch}/{diff} errors: {errors}")

                    res = grade_task.grade_single_task(task, task["ground_truth"]["display"])
                    self.assertTrue(res["correct"], f"Failed grading {arch}/{diff}: {res}")

    def test_jar_buttons_false_premise_and_readme_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "jar_fp"
            canvas, task = generate_task.generate_jar_buttons(
                difficulty="medium", seed=42, mode="false_premise", red_jar=2
            )
            generate_task._write_task_bundle(out, canvas, task)

            ok, errors = validate_task.validate_bundle(out)
            self.assertTrue(ok, f"Validation errors: {errors}")
            self.assertEqual(task["prompt"], "Which numbered jar contains seven or fewer red buttons?")
            self.assertEqual(task["category"], "Negative fact verification (false premise), with an image")
            self.assertEqual(task["ground_truth"]["value"], [1, 3, 4, 5])

            self.assertFalse((out / "prompt.md").exists())
            readme = (out / "README.md").read_text(encoding="utf-8")
            self.assertIn("![Task Image](image.png)", readme)
            self.assertIn("**Prompt**:", readme)
            self.assertIn("**Category**:", readme)
            self.assertIn("**Correct answer**:", readme)
            self.assertIn("**Explain your reasoning, or the twist the model is likely to miss**:", readme)

            # Natural-language sentence mentioning "zero" + "10" in first sentence, "1, 3, 4, and 5" after Therefore.
            sentence_ans = (
                "Jars 1, 3, 4, and 5 contain zero red buttons (Jar 2 contains 10 red buttons). "
                "Therefore, jars 1, 3, 4, and 5 contain seven or fewer red buttons."
            )
            res_ok = grade_task.grade_single_task(task, sentence_ans)
            self.assertTrue(res_ok["correct"], res_ok)

            res_trap = grade_task.grade_single_task(task, "Jar 2")
            self.assertFalse(res_trap["correct"])
            self.assertIn("salience_bias", res_trap["triggered_traps"])

    def test_validator_catches_zero_red_ambiguity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ambiguous"
            canvas, task = generate_task.generate_jar_buttons(difficulty="easy", seed=5, mode="null_set")
            task["prompt"] = "Which jars have 7 or fewer red buttons?"
            generate_task._write_task_bundle(out, canvas, task)
            ok, errors = validate_task.validate_bundle(out)
            self.assertFalse(ok)
            self.assertTrue(any("disagrees with metadata" in e for e in errors))

    def test_clock_unpadded_time_grading_and_prior_trap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "clock"
            canvas, task = generate_task.generate_clock_reading("medium", seed=19)
            generate_task._write_task_bundle(out, canvas, task)
            gt = task["ground_truth"]["display"]
            unpadded = gt.lstrip("0")
            self.assertTrue(grade_task.grade_single_task(task, f"The time is {unpadded}")["correct"])
            prior_time = task["metadata"]["unrotated_prior_time"]
            if prior_time != gt:
                trap_res = grade_task.grade_single_task(task, prior_time)
                self.assertFalse(trap_res["correct"])
                self.assertIn("prior_hallucination", trap_res["triggered_traps"])

    def test_svg_to_png_and_anti_leak_linter(self) -> None:
        leaky_svg = '<svg width="100" height="100"><title>Answer is 2</title><!-- hint --><rect id="correct_box" x="10" y="10" width="20" height="20" fill="red"/></svg>'
        warnings = svg_to_png.lint_svg_for_leaks(leaky_svg)
        self.assertGreaterEqual(len(warnings), 3)

        with tempfile.TemporaryDirectory() as tmp:
            svg_p = Path(tmp) / "t.svg"
            png_p = Path(tmp) / "t.png"
            svg_p.write_text(
                '<svg width="120" height="80"><g transform="translate(10,10)"><circle cx="20" cy="20" r="10" fill="#dc2626"/></g></svg>',
                encoding="utf-8",
            )
            res = svg_to_png.render_svg_to_png(svg_p, png_p, lint=True)
            self.assertEqual(res["warnings"], [])
            self.assertTrue(png_p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_blind_solver_agent_definition_exists(self) -> None:
        agent_md = (REPO_ROOT / ".agents" / "agents" / "blind-solver.md").read_text(encoding="utf-8")
        self.assertIn("name: blind-solver", agent_md)
        self.assertIn("tools: [read_file]", agent_md)

    def test_rubric_grading_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "six_keys_rubric"
            canvas, base_task = generate_task.generate_grid_counting("easy", seed=3)
            task = {
                **base_task,
                "task_id": "six_keys_rubric_test",
                "archetype": "custom_visual",
                "prompt": "Look at the boxes. Which box contains exactly six keys?",
                "ground_truth": {
                    "type": "rubric",
                    "value": "No box contains six keys.",
                    "display": "Must say that no box contains six keys. Answering 'Box 4' is incorrect.",
                },
                "grading": {
                    "mode": "rubric",
                    "case_sensitive": False,
                    "rubric": {
                        "summary": "Must say that no box contains six keys. Answering 'Box 4' is incorrect.",
                        "must_include_all": [
                            ["no box", "none of the boxes", "zero boxes"],
                            ["six keys", "6 keys"],
                        ],
                        "must_not_include": ["box 4"],
                    },
                },
                "agent_traps": [
                    {
                        "trap_id": "false_premise_pick",
                        "description": "Picking Box 4 despite it having 5 keys.",
                        "trap_answers": ["Box 4"],
                    }
                ],
            }
            generate_task._write_task_bundle(out, canvas, task)

            ok, errors = validate_task.validate_bundle(out, strict=True)
            self.assertTrue(ok, f"Strict rubric validation failed: {errors}")

            self.assertTrue(grade_task.grade_single_task(task, "No box contains six keys.")["correct"])
            self.assertTrue(
                grade_task.grade_single_task(
                    task,
                    "Box 4 only has 5 keys.\nTherefore, none of the boxes contain 6 keys.",
                )["correct"]
            )
            trap_res = grade_task.grade_single_task(task, "Box 4")
            self.assertFalse(trap_res["correct"])
            self.assertIn("false_premise_pick", trap_res["triggered_traps"])

    def test_exact_text_semicolon_list_and_strict_format_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "color_list"
            canvas, base_task = generate_task.generate_grid_counting("easy", seed=9)
            task = {
                **base_task,
                "task_id": "color_list_test",
                "archetype": "custom_visual",
                "prompt": "List the three colors shown from left to right, separated by semicolons.",
                "ground_truth": {
                    "type": "text",
                    "value": "red; blue; green",
                    "display": "red; blue; green",
                },
                "grading": {
                    "mode": "exact_text",
                    "separator": ";",
                    "order_sensitive": True,
                    "case_sensitive": False,
                },
                "agent_traps": [],
            }
            generate_task._write_task_bundle(out, canvas, task)
            ok, errors = validate_task.validate_bundle(out, strict=True)
            self.assertTrue(ok, errors)

            self.assertTrue(grade_task.grade_single_task(task, "Red; Blue ; green.")["correct"])
            self.assertFalse(grade_task.grade_single_task(task, "blue; red; green")["correct"])

            # Strict mode catches missing format hint on exact-value prompts.
            task["prompt"] = "What are the three colors shown?"
            generate_task._write_task_bundle(out, canvas, task)
            ok_strict, strict_errors = validate_task.validate_bundle(out, strict=True)
            self.assertFalse(ok_strict)
            self.assertTrue(any("output format" in e for e in strict_errors))

    def test_eligibility_single_image_and_uniqueness_gates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t1 = root / "task_one"
            canvas, task = generate_task.generate_grid_counting("easy", seed=11)
            generate_task._write_task_bundle(t1, canvas, task)

            # Second image in directory must fail validation.
            (t1 / "extra.png").write_bytes((t1 / "image.png").read_bytes())
            ok_img, errs_img = validate_task.validate_bundle(t1)
            self.assertFalse(ok_img)
            self.assertTrue(any("at most one image" in e for e in errs_img))
            (t1 / "extra.png").unlink()

            # Viral prompt must be rejected.
            viral = dict(task, prompt="How many R's are in strawberry? Answer with the number only.")
            ok_viral, errs_viral = validate_task.check_task_eligibility(viral)
            self.assertEqual(len(ok_viral), 1)

            # Prompt >= 500 characters must be rejected; 499 characters must pass.
            long_prompt = ("Count the red triangles. Answer with a single integer only. " + ("x" * 500))[:500]
            errs_long, _ = validate_task.check_task_eligibility(dict(task, prompt=long_prompt))
            self.assertTrue(any("less than 500" in e for e in errs_long))

            ok_499, _ = validate_task.check_task_eligibility(dict(task, prompt=long_prompt[:499]))
            self.assertEqual(ok_499, [])

            # Near-duplicate check across tasks directory.
            t2 = root / "task_two"
            generate_task._write_task_bundle(t2, canvas, task)
            ok_dup, dup_errs = validate_task.validate_bundle(t2, strict=True, check_uniqueness=True, tasks_root=root)
            self.assertFalse(ok_dup)
            self.assertTrue(any("Near-duplicate" in e for e in dup_errs))

    def test_repro_variant_generation_and_reproducibility_grading(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "grid_repro"
            sys.argv = [
                "generate_task.py",
                "--archetype",
                "grid_counting",
                "--difficulty",
                "medium",
                "--seed",
                "21",
                "--target-color",
                "blue",
                "--target-shape",
                "square",
                "--repro-variant",
                "--output-dir",
                str(out),
            ]
            self.assertEqual(generate_task.main(), 0)
            ok_main, errs_main = validate_task.validate_bundle(out, strict=True)
            self.assertTrue(ok_main, errs_main)
            ok_var, errs_var = validate_task.validate_bundle(out / "surface_variant", strict=True)
            self.assertTrue(ok_var, errs_var)

            main_task = json.loads((out / "task.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(main_task["evaluation"]["reworded_prompts"]), 2)
            self.assertIn("BLUE SQUARES", main_task["prompt"])

            trials = [
                {"model": "gemini-4-hydrogen-high", "variant": "original_1", "prediction": "99"},
                {"model": "gemini-4-hydrogen-high", "variant": "reworded", "prediction": "99"},
                {
                    "model": "gemini-4-hydrogen-high",
                    "variant": "surface_variant",
                    "prediction": "99",
                    "task_path": str(out / "surface_variant"),
                },
                {"model": "other-model", "variant": "original_1", "prediction": main_task["ground_truth"]["display"]},
            ]
            rep = grade_task.grade_reproducibility(trials, default_task_path=out)
            self.assertTrue(rep["model_summaries"]["gemini-4-hydrogen-high"]["reproducible_failure"])
            self.assertFalse(rep["model_summaries"]["other-model"]["reproducible_failure"])


if __name__ == "__main__":
    unittest.main()
