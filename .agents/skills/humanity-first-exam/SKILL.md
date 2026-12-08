---
name: humanity-first-exam
description: >-
  Create, render, validate, and grade simple Humanity's First Exam (HFE) visual
  tasks (human-easy, AI-hard) and test them with blind-solver subagents on
  Gemini 4 Hydrogen (High) with reproducibility verification.
---

# Humanity's First Exam (HFE) Task Creator

Keep tasks **simple, clean, and direct**: solvable by a child or non-technical adult with pen and paper in 1–2 minutes, while exposing a reproducible failure of basic reasoning or perception in AI models.

## Evaluation Criteria (All 4 Required)

| # | Criterion | What it means | How to check |
| :--- | :--- | :--- | :--- |
| 1 | **Relatability** | Child or non-technical adult answers easily with pen and paper only (no calculator, search, or code) in ~1–2 minutes. | Would >= 3/4 random adults get it right without tools? No specialist knowledge, trivia, competition math, or niche wordplay. |
| 2 | **Fundamental logic** | Model mistake shows a failure of basic reasoning or perception, not a trick that also fools people. | Tests **one** basic skill; **one** clearly correct answer checkable at a glance. |
| 3 | **Reproducibility** | Failure isn't a fluke; persists across re-runs, prompt rewordings, and surface-detail changes. | Re-run a few times, reword the prompt, and change surface details (names, objects, numbers, image) to confirm the model still fails. |
| 4 | **Uniqueness** | Not a copy of a viral post, existing benchmark, or near-duplicate of other tasks. | Check against existing `tasks/` (`--check-uniqueness`) and avoid famous/viral prompts. |

### What Gets Rejected
- **Needs tools or heavy bookkeeping** (e.g., calendar weekday lookups across months).
- **Niche wordplay or knowledge** (e.g., `"Fox is to trot as quick is to what?"`).
- **Riddles and gotchas** that fool humans too (e.g., `"rode into town on Friday"`).
- **Ambiguous or wrong answer key** (a careful reader can argue for a different answer).
- **Image problems** (AI-generated misspellings, warped details, illegible objects; more than 1 image; answer not determinable from the image alone).
- **Triggers a refusal** (weapons, drugs, medical advice).
- **Copied or famous** (e.g., `"How many R's are in strawberry?"`).
- **Off-limits topics** (recent events, questions about the model itself, safety/jailbreak prompts, opinions, trivia, false claims about private individuals).

### Answer Field, Prompt & Image Rules
- **Prompt length**: Keep `prompt` (and any `reworded_prompts`) strictly **under 500 characters** (`< 500` chars).
- **Exact value**: For one short answer (a number, a name, a list of colors), **put the output format directly in the prompt** (e.g., `"separated by semicolons"` or `"answer with the number only"`).
- **Rubric**: When several phrasings are correct, use `grading.mode = "rubric"` and state **what must be in the answer** and **what counts as wrong** (e.g., `"Must say that no box contains six keys. Answering 'Box 4' is incorrect."`).
- **Images**: At most **one** image per task (`image.png`), legible at normal size, and the answer must be determinable from the image alone.

## Simple 3-Step Flow

### 1. Create the Task

Pick one of two clean paths:

- **Programmatic Archetype** (`jar_buttons`, `grid_counting`, `clock_reading`, `path_connection`, `polygon_overlap`):
  ```bash
  python3 .agents/skills/humanity-first-exam/scripts/generate_task.py \
    --archetype jar_buttons \
    --mode mixed \
    --output-dir tasks/jar_red_buttons
  ```
  (Use `--target-color` / `--target-shape` / `--seed` to build surface-detail variants for reproducibility testing, or `--gradient` for `easy/` + `medium/` + `hard/` tiers.)

- **Custom Simple SVG** (preferred over AI-generated images so there are zero warped details or misspellings):
  1. Write a clean, legible `tasks/<task_name>/image.svg` (no comments, `<title>`, `<desc>`, or answer-leaking IDs).
  2. Rasterize & lint to PNG:
     ```bash
     python3 .agents/skills/humanity-first-exam/scripts/svg_to_png.py \
       tasks/<task_name>/image.svg \
       tasks/<task_name>/image.png \
       --lint
     ```
  3. Write `tasks/<task_name>/task.json` (including `evaluation` metadata and `reworded_prompts`) following [references/grading-and-schema.md](./references/grading-and-schema.md), and `tasks/<task_name>/README.md` with strictly Image, Prompt, Category, Correct answer, and **Explain your reasoning, or the twist the model is likely to miss**.

Then:
- Inspect `image.png` visually using `read_file` to verify legibility at normal size and zero ambiguity.
- Validate strictly and check uniqueness:
  ```bash
  python3 .agents/skills/humanity-first-exam/scripts/validate_task.py \
    tasks/<task_name> \
    --strict \
    --check-uniqueness
  ```

### 2. Trigger `blind-solver` on Gemini 4 Hydrogen (High) (+ Reproducibility)

Strip `**Category**`, `**Correct answer**`, and `**Explain your reasoning, or the twist the model is likely to miss**` from `README.md` (or read `prompt` from `task.json`) and launch `invoke_subagent` calls with `TypeName: "blind-solver"` and `Model: "inherit"` (Gemini 4 Hydrogen (High); no need to test on flash models), passing **ONLY** `image.png` + `Prompt` (**NEVER** pass `README.md`, `Correct answer`, `Category`, reasoning/twist notes, skills, `task.json`, `image.svg`, or extra context):
1. **Original prompt** (run 2+ times to check stability).
2. **Reworded prompt** (from `evaluation.reworded_prompts` or a clear paraphrase keeping the same format instruction).
3. **Surface-detail variant** (e.g., regenerated with a different `--seed` / `--target-color` / changed names, numbers, or objects) to confirm the failure generalizes.

Prompt template for `blind-solver`:
```text
Inspect ONLY this image: <abs_path_to_image.png>
Prompt: <prompt_text_only>
```

### 3. Grade & Report

Run [scripts/grade_task.py](./scripts/grade_task.py) on each subagent answer (or batch-grade reproducibility trials via `--repro-file`):
```bash
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py \
  tasks/<task_name> \
  --prediction "<answer>"
```
Report the task image, ground truth (or rubric), eligibility check summary, and how Gemini 4 Hydrogen (High) performed across original runs, prompt rewordings, and the surface-detail variant.
