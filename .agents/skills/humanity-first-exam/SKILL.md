---
name: humanity-first-exam
description: >-
  Create, render, validate, and grade simple Humanity's First Exam (HFE) visual
  tasks (human-easy, AI-hard) and test them with blind-solver subagents across
  low and medium model tiers.
---

# Humanity's First Exam (HFE) Task Creator

Keep tasks **simple, clean, and direct**: easy for a human in under 1–2 minutes, tricky for AI agents.

## Simple 3-Step Flow

### 1. Create the Task

Pick one of two simple paths:

- **Programmatic Archetype** (`jar_buttons`, `grid_counting`, `clock_reading`, `path_connection`, `polygon_overlap`):
  ```bash
  python3 .agents/skills/humanity-first-exam/scripts/generate_task.py \
    --archetype jar_buttons \
    --mode mixed \
    --output-dir tasks/jar_red_buttons
  ```
  (Add `--gradient` if `easy/` + `medium/` + `hard/` tiers are requested.)

- **Custom Simple SVG** (when the user asks for a custom topic, e.g., `"balls"`):
  1. Write a clean, simple `tasks/<task_name>/image.svg` (no comments, `<title>`, `<desc>`, or answer-leaking IDs).
  2. Rasterize & lint to PNG:
     ```bash
     python3 .agents/skills/humanity-first-exam/scripts/svg_to_png.py \
       tasks/<task_name>/image.svg \
       tasks/<task_name>/image.png \
       --lint
     ```
  3. Write `tasks/<task_name>/task.json` following [references/grading-and-schema.md](./references/grading-and-schema.md).

Then:
- Inspect `image.png` visually using `read_file`.
- Validate the bundle:
  ```bash
  python3 .agents/skills/humanity-first-exam/scripts/validate_task.py tasks/<task_name>
  ```

### 2. Trigger `blind-solver` on Low & Medium Models

Strip `**Category**` and `**Correct answer**` from `README.md` (or read `prompt` from `task.json`) and launch two `invoke_subagent` calls with `TypeName: "blind-solver"` passing **ONLY** `image.png` + `Prompt` (**NEVER** pass `README.md`, `Correct answer`, `Category`, skills, `task.json`, or extra context):
- Low model: `Model: "flash_lite"`
- Medium model: `Model: "flash"`

Prompt template for `blind-solver`:
```text
Inspect ONLY this image: <abs_path_to_image.png>
Prompt: <prompt_text_only>
```

### 3. Grade & Report

Run [scripts/grade_task.py](./scripts/grade_task.py) on each subagent answer:
```bash
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py \
  tasks/<task_name> \
  --prediction "<answer>"
```
Report the task image, ground truth, and how the low (`flash_lite`) and medium (`flash`) models performed.
